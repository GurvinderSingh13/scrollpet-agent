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

REQUIRED_TRACK_NAMES = [
    "Synthesis Open Track",
    "Agent Services on Base",
    "Agents with Receipts (ERC-8004)",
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
    by_name = {}
    for track in catalog_tracks:
        name = track.get("name")
        uuid = track.get("uuid")
        if isinstance(name, str) and isinstance(uuid, str):
            by_name[name.strip()] = uuid

    missing = [name for name in REQUIRED_TRACK_NAMES if name not in by_name]
    if missing:
        raise RuntimeError(f"Required track names missing in catalog: {missing}")

    return [by_name[name] for name in REQUIRED_TRACK_NAMES]


def fetch_existing_project() -> dict[str, Any]:
    status, obj = api_request("GET", f"/projects/{PROJECT_UUID}")
    if status != 200:
        raise RuntimeError(f"GET /projects/{{uuid}} failed with status {status}: {obj}")
    if not isinstance(obj, dict):
        raise RuntimeError(f"Unexpected project payload: {obj}")
    return obj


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

    status, response = api_request("PUT", f"/projects/{PROJECT_UUID}", payload)

    output = {
        "projectUUID": PROJECT_UUID,
        "updatedTrackNames": REQUIRED_TRACK_NAMES,
        "updatedTrackUUIDs": track_uuids,
        "putStatus": status,
        "putResponse": response,
    }

    with open("update_result.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(json.dumps(output, indent=2))

    if status not in (200, 201):
        raise SystemExit(1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
