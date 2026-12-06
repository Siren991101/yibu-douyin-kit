#!/usr/bin/env python3
"""Validate Yibu analysis JSON without network access or third-party packages.

Usage: python3 validate_analysis.py RESULT.json [--taxonomy TAXONOMY.json]
       python3 validate_analysis.py --write-schema [SCHEMA.json]
       python3 validate_analysis.py --check-schema [RESULT.json]

JSON Schema describes the shape and enums. This script additionally validates
references, evidence modalities, quotes, coverage, timestamps and unique IDs.
"""

import argparse
import json
import math
from pathlib import Path
import sys


SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_TAXONOMY = SKILL_DIR / "references" / "taxonomy.json"
DEFAULT_SCHEMA = SKILL_DIR / "references" / "analysis.schema.json"
DIMENSION_FAMILIES = {
    "person": "visual",
    "location": "visual",
    "product_form": "visual",
    "product_expression": "text",
    "action": "visual",
    "consumer_need": "text",
    "time_point": "text",
    "shot_scale": "visual",
    "pain_point": "text",
}
VISUAL_TYPES = {"video", "frame", "visual_description"}
TEXT_TYPES = {"speech", "subtitle", "transcript", "on_screen_text"}
SPOKEN_TYPES = {"speech", "subtitle", "transcript"}
EVIDENCE_TYPES = VISUAL_TYPES | TEXT_TYPES | {"metadata", "comment"}
STATUSES = {"observed", "not_present", "insufficient_evidence", "ambiguous"}
BASIS_DIMENSIONS = {"product_expression", "consumer_need", "pain_point", "time_point"}
REQUIRED_BASIS_DIMENSIONS = {"product_expression", "consumer_need", "pain_point"}


def _reject_constant(value):
    raise ValueError("Non-finite JSON number is not allowed: " + value)


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON object key: " + key)
        result[key] = value
    return result


def read_json(path):
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle, parse_constant=_reject_constant,
                         object_pairs_hook=_unique_object)


def load_taxonomy(path):
    taxonomy = read_json(path)
    if not isinstance(taxonomy, dict):
        raise ValueError("Taxonomy must be an object")
    version = taxonomy.get("taxonomy_version")
    if not isinstance(version, str) or not version.strip():
        raise ValueError("Taxonomy requires a non-empty taxonomy_version")
    dimensions = taxonomy.get("dimensions")
    if not isinstance(dimensions, list):
        raise ValueError("Taxonomy dimensions must be an array")
    found = {}
    for dimension in dimensions:
        if not isinstance(dimension, dict):
            raise ValueError("Every taxonomy dimension must be an object")
        identifier = dimension.get("id")
        if not isinstance(identifier, str) or identifier not in DIMENSION_FAMILIES:
            raise ValueError("Unknown taxonomy dimension: " + str(identifier))
        if identifier in found:
            raise ValueError("Duplicate taxonomy dimension: " + identifier)
        name = dimension.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Taxonomy dimension requires a name: " + identifier)
        values = dimension.get("values")
        if (not isinstance(values, list) or not values
                or any(not isinstance(value, str) or not value.strip() for value in values)
                or len(set(values)) != len(values)):
            raise ValueError("Taxonomy values must be unique non-empty strings: " + identifier)
        if dimension.get("evidence_family") != DIMENSION_FAMILIES[identifier]:
            raise ValueError("Incorrect evidence_family for dimension: " + identifier)
        found[identifier] = dimension
    if set(found) != set(DIMENSION_FAMILIES):
        missing = sorted(set(DIMENSION_FAMILIES) - set(found))
        raise ValueError("Missing taxonomy dimensions: " + ", ".join(missing))
    return taxonomy


def _object_schema(properties, required=None):
    return {"type": "object", "additionalProperties": False,
            "required": list(properties) if required is None else required,
            "properties": properties}


def build_schema(taxonomy):
    """Generate a deterministic Draft 2020-12 schema from the taxonomy."""
    nonempty = {"type": "string", "minLength": 1, "pattern": "\\S"}
    nullable_number = {"type": ["number", "null"], "minimum": 0}
    identifiers = {"type": "array", "uniqueItems": True, "items": nonempty}
    dimensions = {item["id"]: item for item in taxonomy["dimensions"]}
    annotations = {}
    definitions = {}
    for identifier in DIMENSION_FAMILIES:
        values = dimensions[identifier]["values"]
        family = dimensions[identifier]["evidence_family"]
        annotation = _object_schema({
            "label": {"enum": values + [None]},
            "detail": {"type": "string"},
            "status": {"enum": sorted(STATUSES)},
            "evidence_ids": identifiers,
        })
        annotation["description"] = (
            "One primary enum label; detail may describe multiple entities. "
            "Referenced evidence must belong to the " + family + " family.")
        annotation["allOf"] = [{
            "if": {"properties": {"status": {"const": "observed"}}, "required": ["status"]},
            "then": {"properties": {"label": {"enum": values},
                                      "evidence_ids": {"minItems": 1}}},
            "else": {"properties": {"label": {"type": "null"}}},
        }]
        definitions[identifier + "Annotation"] = annotation
        annotations[identifier] = {"$ref": "#/$defs/" + identifier + "Annotation"}
    evidence = _object_schema({
        "id": nonempty,
        "type": {"enum": sorted(EVIDENCE_TYPES)},
        "text": {"type": "string"},
        "at_sec": nullable_number,
    })
    basis = _object_schema({
        "quote": nonempty,
        "reason": nonempty,
        "dimension": {"enum": sorted(BASIS_DIMENSIONS)},
        "label": nonempty,
        "evidence_ids": {**identifiers, "minItems": 1},
    })
    basis["allOf"] = [
        {"if": {"properties": {"dimension": {"const": identifier}},
                "required": ["dimension"]},
         "then": {"properties": {"label": {"enum": dimensions[identifier]["values"]}}}}
        for identifier in sorted(BASIS_DIMENSIONS)
    ]
    segment = _object_schema({
        "id": nonempty,
        "start_sec": nullable_number,
        "end_sec": nullable_number,
        "timing": {"enum": ["exact", "approximate", "unknown"]},
        "evidence": {"type": "array", "items": evidence},
        "annotations": _object_schema(annotations),
        "copywriting_basis": {"type": "array", "items": basis},
    })
    segment["allOf"] = [{
        "if": {"properties": {"timing": {"const": "unknown"}}, "required": ["timing"]},
        "then": {"properties": {"start_sec": {"type": "null"},
                                  "end_sec": {"type": "null"}}},
        "else": {"properties": {"start_sec": {"type": "number", "minimum": 0},
                                  "end_sec": {"type": "number", "minimum": 0}}},
    }]
    schema = _object_schema({
        "video_id": {"type": ["string", "null"]},
        "taxonomy_version": {"const": taxonomy["taxonomy_version"]},
        "segments": {"type": "array", "minItems": 1, "items": segment},
        "missing_data": {"type": "array", "items": {"type": "string"}},
        "notes": {"type": "array", "items": {"type": "string"}},
    })
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    schema["title"] = "Yibu Douyin video analysis"
    schema["description"] = (
        "Generated from taxonomy.json. Run validate_analysis.py for cross-field "
        "constraints: finite timestamps, end after start, unique IDs, valid local "
        "evidence references and modalities, disjoint need/pain evidence, exact "
        "quotes, selected-label matching and required copywriting grounds.")
    schema["$defs"] = definitions
    return schema


def validate_analysis(result, taxonomy):
    """Return all deterministic validation errors; an empty list means valid."""
    errors = []
    dimensions = {item["id"]: item for item in taxonomy["dimensions"]}

    def error(path, message):
        errors.append(path + ": " + message)

    def object_at(value, keys, path):
        if not isinstance(value, dict):
            error(path, "must be an object")
            return False
        for key in sorted(set(keys) - set(value)):
            error(path, "missing required field " + key)
        for key in sorted(set(value) - set(keys)):
            error(path, "unknown field " + key)
        return True

    def string_at(value, path, nonempty=False):
        if not isinstance(value, str):
            error(path, "must be a string")
            return False
        if nonempty and not value.strip():
            error(path, "must be a non-empty string")
            return False
        return True

    def enum_at(value, allowed, path):
        if not isinstance(value, str) or value not in allowed:
            error(path, "must be one of " + ", ".join(sorted(allowed)))
            return False
        return True

    def array_at(value, path):
        if not isinstance(value, list):
            error(path, "must be an array")
            return False
        return True

    def strings_at(value, path, nonempty=False, unique=False):
        if not array_at(value, path):
            return []
        valid = []
        for index, item in enumerate(value):
            if string_at(item, path + "[" + str(index) + "]", nonempty):
                valid.append(item)
        if unique and len(valid) != len(set(valid)):
            error(path, "must not contain duplicate IDs")
        return valid

    def number_at(value, path):
        if type(value) not in (int, float) or (isinstance(value, float) and not math.isfinite(value)):
            error(path, "must be a finite number")
            return False
        if value < 0:
            error(path, "must be non-negative")
            return False
        return True

    root_keys = {"video_id", "taxonomy_version", "segments", "missing_data", "notes"}
    if not object_at(result, root_keys, "$"):
        return errors
    if result.get("video_id") is not None:
        string_at(result.get("video_id"), "$.video_id")
    if result.get("taxonomy_version") != taxonomy["taxonomy_version"]:
        error("$.taxonomy_version", "must equal " + taxonomy["taxonomy_version"])
    for key in ("missing_data", "notes"):
        strings_at(result.get(key), "$." + key)
    if not array_at(result.get("segments"), "$.segments"):
        return errors
    if not result["segments"]:
        error("$.segments", "requires at least one segment")
        return errors
    segment_ids = set()
    for index, segment in enumerate(result["segments"]):
        path = "$.segments[" + str(index) + "]"
        segment_keys = {"id", "start_sec", "end_sec", "timing", "evidence", "annotations", "copywriting_basis"}
        if not object_at(segment, segment_keys, path):
            continue
        identifier = segment.get("id")
        if string_at(identifier, path + ".id", True):
            if identifier in segment_ids:
                error(path + ".id", "duplicate segment ID")
            segment_ids.add(identifier)
        timing = segment.get("timing")
        if enum_at(timing, {"exact", "approximate", "unknown"}, path + ".timing"):
            start, end = segment.get("start_sec"), segment.get("end_sec")
            if timing == "unknown":
                if start is not None or end is not None:
                    error(path, "unknown timing requires null start_sec and end_sec")
            else:
                start_ok = number_at(start, path + ".start_sec")
                end_ok = number_at(end, path + ".end_sec")
                if start_ok and end_ok and end <= start:
                    error(path + ".end_sec", "must be greater than start_sec")

        evidence_by_id = {}
        if array_at(segment.get("evidence"), path + ".evidence"):
            for evidence_index, evidence in enumerate(segment["evidence"]):
                evidence_path = path + ".evidence[" + str(evidence_index) + "]"
                if not object_at(evidence, {"id", "type", "text", "at_sec"}, evidence_path):
                    continue
                evidence_id = evidence.get("id")
                if string_at(evidence_id, evidence_path + ".id", True):
                    if evidence_id in evidence_by_id:
                        error(evidence_path + ".id", "duplicate evidence ID in this segment")
                    else:
                        evidence_by_id[evidence_id] = evidence
                enum_at(evidence.get("type"), EVIDENCE_TYPES, evidence_path + ".type")
                string_at(evidence.get("text"), evidence_path + ".text")
                if evidence.get("at_sec") is not None:
                    number_at(evidence["at_sec"], evidence_path + ".at_sec")

        def references_at(value, refs_path, allowed_types, require=False):
            refs = strings_at(value, refs_path, True, True)
            if require and not refs:
                error(refs_path, "requires at least one evidence ID")
            for ref in refs:
                evidence = evidence_by_id.get(ref)
                if evidence is None:
                    error(refs_path, "unknown evidence ID " + ref)
                elif (not isinstance(evidence.get("type"), str)
                      or evidence["type"] not in allowed_types):
                    error(refs_path, "wrong evidence modality for " + ref)
            return refs

        selected = {}
        annotation_refs = {}
        annotations = segment.get("annotations")
        if object_at(annotations, DIMENSION_FAMILIES, path + ".annotations"):
            for dimension_id in DIMENSION_FAMILIES:
                if dimension_id not in annotations:
                    continue
                annotation = annotations[dimension_id]
                annotation_path = path + ".annotations." + dimension_id
                if not object_at(annotation, {"label", "detail", "status", "evidence_ids"}, annotation_path):
                    continue
                string_at(annotation.get("detail"), annotation_path + ".detail")
                status = annotation.get("status")
                status_ok = enum_at(status, STATUSES, annotation_path + ".status")
                label = annotation.get("label")
                if status_ok:
                    if status == "observed":
                        if enum_at(label, dimensions[dimension_id]["values"], annotation_path + ".label"):
                            selected[dimension_id] = label
                    elif label is not None:
                        error(annotation_path + ".label", "must be null unless status is observed")
                family = dimensions[dimension_id]["evidence_family"]
                allowed_types = VISUAL_TYPES if family == "visual" else TEXT_TYPES
                refs = references_at(annotation.get("evidence_ids"), annotation_path + ".evidence_ids",
                                     allowed_types, status == "observed")
                annotation_refs[dimension_id] = refs
                if status == "observed":
                    readable = [evidence_by_id[ref] for ref in refs if ref in evidence_by_id
                                and isinstance(evidence_by_id[ref].get("type"), str)
                                and evidence_by_id[ref]["type"] in allowed_types
                                and isinstance(evidence_by_id[ref].get("text"), str)
                                and evidence_by_id[ref]["text"].strip()]
                    if not readable:
                        message = ("observed visual annotation requires non-empty visual evidence description"
                                   if family == "visual" else
                                   "observed text annotation requires non-empty text evidence")
                        error(annotation_path, message)
                    if dimension_id == "pain_point" and label == "无明确痛点":
                        if not any(item.get("type") in SPOKEN_TYPES for item in readable):
                            error(annotation_path, "无明确痛点 requires readable speech, subtitle or transcript evidence")
            # Only two affirmative observations are duplicate annotations.
            # Absence findings may share their supporting subtitle evidence.
            if ("consumer_need" in selected and "pain_point" in selected
                    and selected["pain_point"] != "无明确痛点"):
                need_refs = set(annotation_refs.get("consumer_need", []))
                pain_refs = set(annotation_refs.get("pain_point", []))
                overlap = need_refs & pain_refs
                if overlap:
                    error(path + ".annotations", "consumer_need and pain_point must use separate evidence IDs: "
                          + ", ".join(sorted(overlap)))
                else:
                    def referenced_texts(refs):
                        return {evidence_by_id[ref]["text"].strip() for ref in refs
                                if ref in evidence_by_id
                                and isinstance(evidence_by_id[ref].get("type"), str)
                                and evidence_by_id[ref]["type"] in TEXT_TYPES
                                and isinstance(evidence_by_id[ref].get("text"), str)
                                and evidence_by_id[ref]["text"].strip()}

                    if referenced_texts(need_refs) & referenced_texts(pain_refs):
                        error(path + ".annotations", "consumer_need and pain_point must not reuse identical "
                              "non-empty evidence text under different IDs")

        covered = set()
        if array_at(segment.get("copywriting_basis"), path + ".copywriting_basis"):
            for basis_index, basis in enumerate(segment["copywriting_basis"]):
                basis_path = path + ".copywriting_basis[" + str(basis_index) + "]"
                if not object_at(basis, {"quote", "reason", "dimension", "label", "evidence_ids"}, basis_path):
                    continue
                before = len(errors)
                quote_ok = string_at(basis.get("quote"), basis_path + ".quote", True)
                string_at(basis.get("reason"), basis_path + ".reason", True)
                dimension_id = basis.get("dimension")
                dimension_ok = enum_at(dimension_id, BASIS_DIMENSIONS, basis_path + ".dimension")
                label_ok = string_at(basis.get("label"), basis_path + ".label", True)
                if dimension_ok and label_ok and selected.get(dimension_id) != basis["label"]:
                    error(basis_path + ".label", "must match an observed label for this dimension")
                refs = references_at(basis.get("evidence_ids"), basis_path + ".evidence_ids", TEXT_TYPES, True)
                if dimension_ok:
                    selected_refs = annotation_refs.get(dimension_id, [])
                    if any(ref not in selected_refs for ref in refs):
                        error(basis_path + ".evidence_ids", "must reference evidence used by this dimension's annotation")
                if quote_ok:
                    texts = [evidence_by_id[ref].get("text") for ref in refs if ref in evidence_by_id
                             and isinstance(evidence_by_id[ref].get("type"), str)
                             and evidence_by_id[ref]["type"] in TEXT_TYPES]
                    if not any(isinstance(text, str) and basis["quote"] in text for text in texts):
                        error(basis_path + ".quote", "must be an exact substring of associated text evidence")
                if dimension_ok and len(errors) == before:
                    covered.add(dimension_id)
        for dimension_id in sorted(REQUIRED_BASIS_DIMENSIONS & set(selected)):
            if dimension_id not in covered:
                error(path + ".copywriting_basis", "missing valid basis for observed " + dimension_id)
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("result", nargs="?", help="Analysis JSON to validate")
    parser.add_argument("--taxonomy", type=Path, default=DEFAULT_TAXONOMY)
    parser.add_argument("--write-schema", nargs="?", const=str(DEFAULT_SCHEMA), metavar="PATH",
                        help="Generate a JSON Schema, optionally at PATH")
    parser.add_argument("--check-schema", action="store_true",
                        help="Check bundled schema matches taxonomy and generator")
    args = parser.parse_args(argv)
    if args.result is None and args.write_schema is None and not args.check_schema:
        parser.error("RESULT.json is required unless generating or checking schema")
    try:
        taxonomy = load_taxonomy(args.taxonomy)
        schema = build_schema(taxonomy)
        if args.write_schema is not None:
            Path(args.write_schema).write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if args.check_schema and read_json(DEFAULT_SCHEMA) != schema:
            raise ValueError("Bundled analysis.schema.json is inconsistent; regenerate with --write-schema")
        if args.result is not None:
            result = read_json(args.result)
            errors = validate_analysis(result, taxonomy)
            response = {"ok": not errors, "errors": errors}
            if not errors:
                response.update({"video_id": result["video_id"], "segments": len(result["segments"]),
                                 "taxonomy_version": taxonomy["taxonomy_version"]})
            print(json.dumps(response, ensure_ascii=False, indent=2))
            return 1 if errors else 0
        print(json.dumps({"ok": True, "taxonomy_version": taxonomy["taxonomy_version"],
                          "schema_generated": args.write_schema,
                          "schema_checked": args.check_schema}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, TypeError) as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main())
