"""Export historical, per-native-image reference evidence without editing it.

Only writes docs/IMAGE_REFERENCE_REVIEW.json and .md. No generation, image
editing, reference-library writes, Git operations, or approval claims.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import ntpath
from pathlib import Path


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


class Exporter:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.hashes = {}
        self.issues = []
        # Existing local copies may preserve exact historic inputs after a
        # shared external reference changes. Identify by SHA, never by name.
        self.archives_by_sha = {}
        for path in sorted((self.root / "docs/reference-images").glob("*.png")):
            self.archives_by_sha.setdefault(self.digest(path), []).append(path)

    def resolve(self, value, base=None):
        path = Path(value)
        if path.is_absolute():
            return path
        direct = self.root / path
        if direct.exists() or base is None:
            return direct
        return Path(base) / path

    @staticmethod
    def absolute(path):
        return Path(path).resolve().as_posix()

    def key(self, value, base=None):
        return ntpath.normcase(ntpath.normpath(str(self.resolve(value, base))))

    def digest(self, path):
        path = Path(path)
        if path not in self.hashes:
            self.hashes[path] = hashlib.sha256(path.read_bytes()).hexdigest()
        return self.hashes[path]

    def file_check(self, path, expected=None):
        path = Path(path)
        exists = path.is_file()
        actual = self.digest(path) if exists else None
        state = ("missing" if not exists else "sha-not-disclosed" if not expected
                 else "matched" if actual == expected else "sha-mismatch")
        return {"absolutePath": self.absolute(path), "exists": exists,
                "recordedSHA256": expected, "currentSHA256": actual, "status": state}

    def error(self, code, output, detail):
        self.issues.append({"code": code, "outputAbsolutePath": output, "detail": detail})

    @staticmethod
    def parents(value):
        if isinstance(value, str):
            yield {"file": value}
        elif isinstance(value, list):
            for item in value:
                yield from Exporter.parents(item)
        elif isinstance(value, dict):
            if isinstance(value.get("file"), str):
                yield value
            else:
                for item in value.values():
                    yield from Exporter.parents(item)

    def composition(self, path):
        """Only expand explicit direct parents; never infer a complete lineage."""
        sidecar = Path(str(path) + ".derivation.json")
        if not sidecar.is_file():
            return {"status": "no-composition-sidecar", "containedOriginalImages": []}
        d = read_json(sidecar)
        originals = list(self.parents(d.get("derivedFrom", [])))
        return {"status": "explicit-derived-input-parents", "recordAbsolutePath": self.absolute(sidecar),
                "recordSHA256": self.digest(sidecar), "operation": d.get("operation"),
                "containedOriginalImages": [dict(self.file_check(self.resolve(x["file"], sidecar.parent), x.get("sha256")),
                    purpose="已记录的拼装/派生直接来源；并非另一个直接提交的生成输入。",
                    sourceRecordAbsolutePath=self.absolute(self.resolve(x.get("record", x.get("generationRecord")), sidecar.parent))
                    if x.get("record", x.get("generationRecord")) else None) for x in originals],
                "lineageScope": "Only the recorded direct parents, not an inferred native-master chain."}

    def item(self, row, native_keys):
        rp = self.root / row["record"]
        output = self.absolute(self.root / row["file"])
        record_check = self.file_check(rp, row.get("recordSHA256"))
        if record_check["status"] != "matched":
            self.error("generation-record-missing-or-stale", output, record_check)
        d = read_json(rp) if rp.is_file() else {}
        output_check = self.file_check(self.root / row["file"], row.get("sha256"))
        if output_check["status"] != "matched":
            self.error("retained-native-output-missing-or-stale", output, output_check)
        params = d.get("submittedParameters", {})
        refs = d.get("references", [])
        disclosed = isinstance(params.get("referenced_image_paths"), list)
        submitted = params.get("referenced_image_paths", []) if disclosed else []
        described = [x.get("submittedPath", x.get("path")) for x in refs]
        order_match = disclosed and all(described) and [self.key(x, rp.parent) for x in submitted] == [self.key(x, rp.parent) for x in described]
        if disclosed and not submitted and not refs:
            order_match = True
        if disclosed and not order_match:
            self.error("generation-reference-order-or-path-mismatch", output, {"submitted": submitted, "metadata": described})
        audit_submitted = row.get("submittedParameters", {}).get("referenced_image_paths")
        snapshot_match = (isinstance(audit_submitted, list) and disclosed and
                          [self.key(x, rp.parent) for x in audit_submitted] == [self.key(x, rp.parent) for x in submitted])
        if isinstance(audit_submitted, list) and disclosed and not snapshot_match:
            self.error("audit-and-generation-inputs-mismatch", output, {"audit": audit_submitted, "generation": submitted})
        call_name = row.get("callRecord") or d.get("evidence", {}).get("callRecord")
        call = {"status": "not-disclosed", "absolutePath": None, "referenceOrderMatches": None}
        if call_name:
            cp = self.resolve(call_name, rp.parent)
            call_check = self.file_check(cp, row.get("callRecordSHA256"))
            call = dict(call_check, referenceOrderMatches=None)
            if not cp.is_file():
                self.error("call-record-missing", output, call_check)
            else:
                c = read_json(cp)
                cparams = c.get("submittedParameters", c.get("args", {}))
                cref = cparams.get("referenced_image_paths")
                if isinstance(cref, list) and disclosed:
                    match = [self.key(x, cp.parent) for x in cref] == [self.key(x, rp.parent) for x in submitted]
                    call.update(status="matched" if match else "reference-order-mismatch", referenceOrderMatches=match)
                    if not match:
                        self.error("call-and-generation-reference-order-mismatch", output, {"call": cref, "generation": submitted})
                else:
                    call["status"] = "input-paths-not-disclosed"
                if call_check["status"] in ("missing", "sha-mismatch"):
                    self.error("call-record-hash-mismatch", output, call_check)
        direct = []
        for i, name in enumerate(submitted):
            metadata = refs[i] if i < len(refs) and self.key(described[i], rp.parent) == self.key(name, rp.parent) else {}
            actual_input = self.resolve(name, rp.parent)
            evidence = self.resolve(metadata.get("path", name), rp.parent)
            expected = metadata.get("sha256")
            recorded_path_check = self.file_check(evidence, expected)
            evidence_selection = "recorded-reference-path"
            if recorded_path_check["status"] in ("missing", "sha-mismatch") and expected in self.archives_by_sha:
                evidence = self.archives_by_sha[expected][0]
                evidence_selection = "existing-local-copy-matched-by-recorded-SHA256"
            checked = self.file_check(evidence, expected)
            archived = self.key(actual_input) != self.key(evidence)
            if checked["status"] in ("missing", "sha-mismatch"):
                self.error("reference-evidence-missing-or-hash-mismatch", output, checked)
            composite = self.composition(evidence)
            for parent in composite["containedOriginalImages"]:
                if parent["status"] in ("missing", "sha-mismatch"):
                    self.error("composite-parent-missing-or-hash-mismatch", output, parent)
            direct.append({"order": i + 1, "inputKind": "direct-image-input",
                           "submittedAbsolutePath": self.absolute(actual_input),
                           "evidenceAbsolutePath": self.absolute(evidence),
                           "purpose": metadata.get("purpose") or "用途未披露；不从提示词推造。",
                           "purposeDisclosure": "recorded" if metadata.get("purpose") else "not-disclosed",
                           "referenceCheck": checked, "recordedReferencePathCurrentCheck": recorded_path_check,
                           "evidenceSelection": evidence_selection, "archivedExactInput": archived,
                           "submittedPathCurrentCheck": self.file_check(actual_input, expected) if archived else checked,
                           "archiveNote": "提交路径保持历史原值；当前精确保留副本按历史SHA核对。外部/原路径当前字节可能已改变；归档路径不被声称为当时实际提交路径，历史生成记录未改。" if archived else None,
                           "alsoRetainedNativeParent": self.key(evidence) in native_keys,
                           "composition": composite})
        prompt_name = d.get("promptFile") or row.get("promptFile")
        return {"outputAbsolutePath": output, "outputCheck": output_check,
                "generationRecordAbsolutePath": self.absolute(rp), "generationRecordCheck": record_check,
                "generatedAt": d.get("generatedAt", row.get("generatedAt")),
                "promptRecordAbsolutePath": self.absolute(self.resolve(prompt_name, rp.parent)) if prompt_name else None,
                "referenceDisclosure": "recorded-image-inputs" if submitted else "explicitly-no-reference" if disclosed else "input-information-not-disclosed",
                "metadataOrderMatchesSubmittedParameters": order_match if disclosed else None,
                "auditSnapshotInputOrderMatches": snapshot_match if isinstance(audit_submitted, list) else None,
                "directImageInputs": direct, "metadataOnlyReferences": refs if not disclosed else [],
                "callRecord": call, "actualModel": d.get("actualModel"), "actualQuality": d.get("actualQuality"),
                "preGenerationActualOpenEvidence": "not-independently-reverified; historical records are not rewritten",
                "formalResourceIndexAbsolutePath": self.absolute(self.root / "docs/ART_RESOURCE_INDEX.json"),
                "formalResourceLinkRule": "Consult the index and its sourceManifest/explicit sidecar parents. Direct generation inputs above are not derivative export parents or a complete inferred resource chain.",
                "userArtApproval": "pending", "unityValidated": False}

    def legacy_direct_copies(self):
        """Keep exact copied historical controls separate from generated art."""
        manifest = self.root / "records/historical-source-archives.json"
        if not manifest.is_file():
            return {"status": "archive-record-not-present", "recordAbsolutePath": self.absolute(manifest), "entries": []}
        entries = []
        for item in read_json(manifest).get("entries", []):
            rp = self.resolve(item["historicalRecordAbsolutePath"])
            rp_check = self.file_check(rp, item.get("historicalRecordSHA256"))
            d = read_json(rp) if rp.is_file() else {}
            parent = d.get("derivedFrom", {})
            expected = parent.get("sha256")
            original = self.resolve(parent.get("file", item["originalSourceAbsolutePath"]), rp.parent)
            copy = self.resolve(d.get("file", item["retainedByteCopyAbsolutePath"]), rp.parent)
            archive = self.resolve(item["archiveAbsolutePath"])
            copied_check = self.file_check(copy, expected)
            archived_check = self.file_check(archive, expected)
            path_match = (self.key(original) == self.key(item["originalSourceAbsolutePath"]) and
                          self.key(copy) == self.key(item["retainedByteCopyAbsolutePath"]))
            declared_hashes_match = bool(expected) and all(item.get(k) == expected for k in
                ("recordedSourceSHA256", "retainedCopySHA256", "archiveSHA256"))
            exact_copy = d.get("operation") == "byte-for-byte copy; no AI, crop, or resampling"
            verified = (rp_check["status"] == "matched" and copied_check["status"] == "matched" and
                        archived_check["status"] == "matched" and path_match and declared_hashes_match and exact_copy and
                        d.get("sha256") == expected)
            entry = {"originalSourceAbsolutePath": self.absolute(original),
                     "originalSourceCurrentCheck": self.file_check(original, expected),
                     "retainedByteCopyAbsolutePath": self.absolute(copy), "retainedCopyCheck": copied_check,
                     "archiveAbsolutePath": self.absolute(archive), "archiveCheck": archived_check,
                     "historicalRecordAbsolutePath": self.absolute(rp), "historicalRecordCheck": rp_check,
                     "recordedSourceSHA256": expected, "historicalOperation": d.get("operation"),
                     "archiveRecordPathsMatchHistoricalRecord": path_match,
                     "archiveRecordHashesMatchHistoricalSource": declared_hashes_match,
                     "checkResult": "exact-retained-source-bytes-preserved" if verified else "source-preservation-evidence-failed",
                     "evidenceBoundary": "原F路径目前不可用时，只证明现存直接副本及归档与旧记录源SHA一致；并非独立恢复或重新验证了F原件。不是生成输入、原生母图或新绘图。",
                     "independentlyRecoveredExternalOriginal": False,
                     "countsAsNativeGeneration": False, "countsAsGenerationImageInput": False}
            entries.append(entry)
            if not verified:
                self.error("legacy-direct-copy-preservation-failed", self.absolute(copy), entry)
        return {"status": "checked-existing-preservation-record", "recordAbsolutePath": self.absolute(manifest),
                "recordSHA256": self.digest(manifest), "entries": entries}

    def build(self):
        audit_path = self.root / "records/full-game-art-audit.json"
        audit = read_json(audit_path)
        records = audit["generationRecords"]
        retained = [x for x in records if x.get("retained") is True]
        native_keys = {self.key(self.root / x["file"]) for x in retained}
        items = [self.item(x, native_keys) for x in retained]
        legacy = self.legacy_direct_copies()
        inputs = [x for item in items for x in item["directImageInputs"]]
        parents = [x for ref in inputs for x in ref["composition"]["containedOriginalImages"]]
        stats = {"indexedGenerationRecords": len(records), "retainedNativeImages": len(items),
                 "retiredRecordsExcluded": len(records) - len(items), "directImageInputOccurrences": len(inputs),
                 "uniqueSubmittedReferencePaths": len({x["submittedAbsolutePath"] for x in inputs}),
                 "referenceChecksMatched": sum(x["referenceCheck"]["status"] == "matched" for x in inputs),
                 "separateCallRecords": sum(x["callRecord"]["absolutePath"] is not None for x in items),
                 "separateCallRecordsNotDisclosed": sum(x["callRecord"]["absolutePath"] is None for x in items),
                 "referenceInputDisclosure": dict(Counter(x["referenceDisclosure"] for x in items)),
                 "archivedExactInputOccurrences": sum(x["archivedExactInput"] for x in inputs),
                 "externalOrOriginalPathChangesResolvedByExactArchive": sum(x["evidenceSelection"] == "existing-local-copy-matched-by-recorded-SHA256" for x in inputs),
                 "explicitCompositeParentOccurrences": len(parents), "issues": len(self.issues)}
        stats["legacyDirectCopySourcesSeparatelyListed"] = len(legacy["entries"])
        return {"schema": "cloud-route.image-reference-review.v1", "project": "云途万里",
                "exportedAt": datetime.now(timezone.utc).isoformat(),
                "scope": "Documentary verification of actual historical per-native-image reference inputs; no images generated/edited and no historical records rewritten.",
                "baselineAudit": {"absolutePath": self.absolute(audit_path), "sha256": self.digest(audit_path),
                                  "finishedAt": audit.get("finishedAt"), "worldSourceRequirements": audit.get("coverage", {}).get("sourceRequirements")},
                "status": "records-consistent-with-disclosures" if not self.issues else "reference-evidence-issues-found",
                "summary": stats, "issues": self.issues,
                "disclosures": ["No separate call receipt is not proof of no reference. Those items rely on the historical generation record's submittedParameters and reference SHA entries.",
                                "Current reference bytes/hash and recorded input order can be checked; this export does not retroactively prove that a human opened each input before its historic call.",
                                "Composite/assembled references list only explicitly recorded direct source images. They are not additional direct generation inputs.",
                                "Derived formal PNGs inherit source records; they are not counted as separate native generations. No undocumented full-chain mapping is invented.",
                                "Missing, explicitly no reference, and undisclosed input metadata are distinct states. Mechanical consistency does not confer user art approval."],
                "retiredRecords": [{"recordAbsolutePath": self.absolute(self.root / x["record"]),
                                    "formerOutputAbsolutePath": self.absolute(self.root / x["file"]),
                                    "retirementReason": x.get("retirementReason")} for x in records if not x.get("retained")],
                "images": items, "legacyDirectCopySources": legacy,
                "userArtApproval": "pending", "unityValidated": False}


def markdown(report):
    s = report["summary"]
    out = ["# 云途万里 · 逐图实际参考记录", "",
           "本表仅整理已保留原生母图的历史真实输入；未生成或编辑图片，未改写生成记录。参考候选库不是实际输入。", "",
           f"核查时间（UTC）：`{report['exportedAt']}`。基线包含550项世界需求；逐图范围为{s['retainedNativeImages']}张保留原生母图，另有{s['retiredRecordsExcluded']}份废弃记录不计当前母图。", "",
           f"共{s['directImageInputOccurrences']}次直接图像输入，{s['referenceChecksMatched']}次参考原件SHA匹配；其中{s['externalOrOriginalPathChangesResolvedByExactArchive']}次外部参考路径当前字节已变，已用既有本地副本按历史SHA核实原件。独立调用记录{s['separateCallRecords']}份，未披露独立调用记录{s['separateCallRecordsNotDisclosed']}份；未解决实际问题{s['issues']}项。机器记录为 [IMAGE_REFERENCE_REVIEW.json](IMAGE_REFERENCE_REVIEW.json)。", "",
           "未披露独立调用回执的图，以现存逐图生成记录中的 submittedParameters、references 和 SHA 为依据，不补称另有工具回执。历史调用前是否实际打开参考不在本次重新证明；最终用户审美批准仍待确认，Unity尚未接入。", "",
           "正式派生资源见 [完整索引](ART_RESOURCE_INDEX.json) 及其中 sourceManifest、逐图 sidecar；下表直接输入不等于派生导出父件，不推造未记录的全链来源。", ""]
    for i, item in enumerate(report["images"], 1):
        out += [f"## {i:02d} · {Path(item['outputAbsolutePath']).name}", "",
                f"成图：`{item['outputAbsolutePath']}`  ",
                f"生成记录：`{item['generationRecordAbsolutePath']}`  ",
                f"母图／记录SHA：{item['outputCheck']['status']} / {item['generationRecordCheck']['status']}。调用记录：`{item['callRecord']['absolutePath'] or '未披露独立记录'}`（{item['callRecord']['status']}）。  ",
                f"参考顺序与逐图参数一致：{item['metadataOrderMatchesSubmittedParameters']}；与审计快照一致：{item['auditSnapshotInputOrderMatches']}。", ""]
        if not item["directImageInputs"]:
            out += ["参考图：无（参数明确为空）。" if item["referenceDisclosure"] == "explicitly-no-reference" else "参考图输入：未披露；不将元数据或候选参考伪称实际输入。", ""]
        for ref in item["directImageInputs"]:
            out += [f"- 输入{ref['order']}：`{ref['submittedAbsolutePath']}` — {ref['purpose']}；直接图像输入。",
                    f"  当前保留原件：`{ref['evidenceAbsolutePath']}`；存在：{ref['referenceCheck']['exists']}；SHA：{ref['referenceCheck']['status']}。",
                    f"  记录SHA：`{ref['referenceCheck']['recordedSHA256'] or '未披露'}`；当前SHA：`{ref['referenceCheck']['currentSHA256'] or '缺失'}`。"]
            if ref["archivedExactInput"]:
                out += [f"  原提交路径当前状态：{ref['submittedPathCurrentCheck']['status']}；当前SHA：`{ref['submittedPathCurrentCheck']['currentSHA256'] or '缺失'}`。{ref['archiveNote']}",
                        f"  保留副本识别方式：{ref['evidenceSelection']}；逐图元数据原reference路径状态：{ref['recordedReferencePathCurrentCheck']['status']}。"]
            if ref["alsoRetainedNativeParent"]:
                out += ["  此输入亦为已保留原生母图；本条仍记录其作为本次生成直接参考的事实。"]
            comp = ref["composition"]
            if comp["containedOriginalImages"]:
                out += [f"  拼装／派生参考记录：`{comp['recordAbsolutePath']}`；仅下列已记录原图经此输入进入，未作为额外直接输入："]
                for original in comp["containedOriginalImages"]:
                    out += [f"  - `{original['absolutePath']}` — 已记录的拼装／派生直接来源；SHA：{original['status']}。"]
        out += ["", "用户审美批准：待确认；Unity运行验收：未开展。", ""]
    out += ["## 历史直接复制控件来源（单独附录）", "",
            "下列条目不计入90张原生母图或295次生成图像输入。归档取自现存逐字节副本，与旧记录源SHA一致；原F路径的缺失保留披露，不冒称独立找回F原件。", ""]
    for item in report["legacyDirectCopySources"]["entries"]:
        out += [f"- 原F来源：`{item['originalSourceAbsolutePath']}`；当前：{item['originalSourceCurrentCheck']['status']}。",
                f"  保留的逐字节副本：`{item['retainedByteCopyAbsolutePath']}`；SHA：{item['retainedCopyCheck']['status']}。",
                f"  本地归档：`{item['archiveAbsolutePath']}`；SHA：{item['archiveCheck']['status']}。",
                f"  旧来源SHA：`{item['recordedSourceSHA256']}`；副本当前SHA：`{item['retainedCopyCheck']['currentSHA256']}`；归档当前SHA：`{item['archiveCheck']['currentSHA256']}`。",
                f"  历史记录：`{item['historicalRecordAbsolutePath']}`；检查：{item['historicalRecordCheck']['status']}；操作原文：{item['historicalOperation']}。",
                f"  结果：{item['checkResult']}。{item['evidenceBoundary']}", ""]
    out += ["## 废弃历史记录", ""]
    for row in report["retiredRecords"]:
        out += [f"- `{row['recordAbsolutePath']}` — {row['retirementReason']}。不计当前母图。"]
    if report["issues"]:
        out += ["", "## 实际问题", "", "```json", json.dumps(report["issues"], ensure_ascii=False, indent=2), "```"]
    out += ["", "重跑：`C:\\Python314\\python.exe tools/export_reference_review.py`。仅写本JSON与Markdown，不修改生产资源、原始记录或F盘。", ""]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    exporter = Exporter(args.root)
    report = exporter.build()
    for name, content in [("docs/IMAGE_REFERENCE_REVIEW.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n"),
                          ("docs/IMAGE_REFERENCE_REVIEW.md", markdown(report))]:
        (exporter.root / name).write_text(content, encoding="utf-8")
    print(json.dumps({"status": report["status"], "summary": report["summary"]}, ensure_ascii=False))
    return 1 if report["issues"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
