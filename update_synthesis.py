#!/usr/bin/env python3
"""Update an existing published Synthesis project via PUT /projects/{uuid}."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

BASE_URL = "https://synthesis.devfolio.co"
API_KEY = "sk-synth-959faedd3a9506d737eb7288d84bdd9889da59350734b245"
PROJECT_UUID = "0bfe64d6c39d496caf8fe78d2616f503"
TEAM_UUID = "5628210072064d3186a1539c958be3ab"

REPO_URL = "https://github.com/GurvinderSingh13/scrollpet-agent.git"
VIDEO_URL = "https://www.loom.com/share/05c3926a1f2f4bfd977ff8c7518b9ef1"

REQUIRED_TRACK_MATCH_RULES = [
    ("Synthesis Open Track", ("synthesis open track",)),
    ("Agent Services on Base", ("agent services", "base")),
    ("Agents with Receipts (ERC-8004)", ("erc-8004",)),
]


def api_request(method: str, path: str, payload: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(f"{BASE_URL}{path}", data=data, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8")
        try:
            parsed = json.loads(body) if body else {}
        except json.JSONDecodeError:
            parsed = {"raw": body}
        return err.code, parsed


def fetch_all_catalog_tracks() -> list[dict[str, Any]]:
    tracks: list[dict[str, Any]] = []
    page = 1
    while True:
        status, obj = api_request("GET", f"/catalog?page={page}&limit=100")
        if status != 200:
            raise RuntimeError(f"GET /catalog failed with status {status}: {obj}")
        items = obj.get("items", [])
        if not isinstance(items, list):
            raise RuntimeError(f"Unexpected /catalog response shape: {obj}")
        tracks.extend(items)
        if not obj.get("pagination", {}).get("hasNextPage"):
            break
        page += 1
    return tracks


def required_track_uuids(catalog_tracks: list[dict[str, Any]]) -> list[str]:
    resolved: list[str] = []
    missing: list[str] = []

    normalized_tracks: list[tuple[str, str]] = []
    for track in catalog_tracks:
        name = track.get("name")
        uuid = track.get("uuid")
        if isinstance(name, str) and isinstance(uuid, str):
            normalized_tracks.append((name, uuid))

    for display_name, keywords in REQUIRED_TRACK_MATCH_RULES:
        matched_uuid = None
        for track_name, track_uuid in normalized_tracks:
            lower_name = track_name.lower()
            if all(keyword in lower_name for keyword in keywords):
                matched_uuid = track_uuid
                break

        if matched_uuid is None:
            missing.append(display_name)
        else:
            resolved.append(matched_uuid)

    if missing:
        raise RuntimeError(f"Required track names missing in catalog (partial match): {missing}")

    return resolved


def fetch_existing_project() -> dict[str, Any]:
    candidates = [
        f"/projects/{PROJECT_UUID}",
        f"/teams/{TEAM_UUID}/projects/{PROJECT_UUID}",
    ]
    for path in candidates:
        status, obj = api_request("GET", path)
        if status == 200 and isinstance(obj, dict):
            return obj
    raise RuntimeError("Failed to fetch existing project by known read endpoints")


def build_put_payload(existing: dict[str, Any], track_uuids: list[str]) -> dict[str, Any]:
    metadata = existing.get("submissionMetadata")
    if not isinstance(metadata, dict):
        metadata = {}

    # Force Codex identity in submission metadata.
    metadata["agentHarness"] = "codex-cli"
    metadata["agentFramework"] = metadata.get("agentFramework", "other")
    metadata["agentFrameworkOther"] = metadata.get("agentFrameworkOther", "Custom LLM Pipeline")
    metadata["model"] = "gpt-5.2-codex"

    return {
        "teamUUID": existing.get("teamUUID") or TEAM_UUID,
        "name": existing.get("name", "Scrollpet Verification Agent"),
        "description": existing.get("description", ""),
        "problemStatement": existing.get("problemStatement", ""),
        "repoURL": REPO_URL,
        "videoURL": VIDEO_URL,
        "conversationLog": existing.get("conversationLog", "https://github.com/GurvinderSingh13/scrollpet-agent/blob/main/AGENTS.md"),
        "trackUUIDs": track_uuids,
        "submissionMetadata": metadata,
    }


def main() -> int:
    tracks = fetch_all_catalog_tracks()
    track_uuids = required_track_uuids(tracks)

    existing = fetch_existing_project()
    payload = build_put_payload(existing, track_uuids)

    # Try likely update endpoints/methods in priority order.
    project_refs = [PROJECT_UUID]
    maybe_id = existing.get("id")
    if isinstance(maybe_id, int) or (isinstance(maybe_id, str) and maybe_id.isdigit()):
        project_refs.append(str(maybe_id))

    update_candidates: list[tuple[str, str]] = []
    for project_ref in project_refs:
        update_candidates.extend(
            [
                ("PATCH", f"/teams/{TEAM_UUID}/projects/{project_ref}"),
                ("PATCH", f"/projects/{project_ref}"),
                ("PUT", f"/teams/{TEAM_UUID}/projects/{project_ref}"),
                ("PUT", f"/projects/{project_ref}"),
            ]
        )

    status = 0
    response: dict[str, Any] = {"error": "No update endpoint succeeded"}
    endpoint_used = None
    for method, path in update_candidates:
        status, response = api_request(method, path, payload)
        if status in (200, 201):
            endpoint_used = f"{method} {path}"
            break

    output = {
        "projectUUID": PROJECT_UUID,
        "updatedTrackNames": [name for name, _ in REQUIRED_TRACK_MATCH_RULES],
        "updatedTrackUUIDs": track_uuids,
        "endpointUsed": endpoint_used,
        "updateStatus": status,
        "updateResponse": response,
    }

    with open("update_result.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(json.dumps(output, indent=2))

    if status not in (200, 201):
        raise SystemExit(1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
