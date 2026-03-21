#!/usr/bin/env python3
"""Update track UUIDs for a Synthesis project and publish it."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

BASE_URL = "https://synthesis.devfolio.co"
API_KEY = "sk-synth-959faedd3a9506d737eb7288d84bdd9889da59350734b245"
TEAM_UUID = "5628210072064d3186a1539c958be3ab"
PROJECT_UUID = "7aa913cc147640e5a88d073213513f79"

REQUIRED_TRACK_NAMES = [
    "Synthesis Open Track",
    "Agent Services on Base",
    "Agents with Receipts (ERC-8004)",
]


def api_request(method: str, path: str, payload: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}",
    }
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(f"{BASE_URL}{path}", data=body, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = resp.read().decode("utf-8")
            return resp.status, json.loads(data) if data else {}
    except urllib.error.HTTPError as err:
        data = err.read().decode("utf-8")
        try:
            return err.code, json.loads(data) if data else {}
        except json.JSONDecodeError:
            return err.code, {"raw": data}


def fetch_catalog_tracks() -> list[dict[str, Any]]:
    page = 1
    tracks: list[dict[str, Any]] = []

    while True:
        status, obj = api_request("GET", f"/catalog?page={page}&limit=100")
        if status != 200:
            raise RuntimeError(f"GET /catalog failed with {status}: {obj}")

        items = obj.get("items", [])
        if not isinstance(items, list):
            raise RuntimeError(f"Unexpected /catalog payload: {obj}")
        tracks.extend(items)

        pagination = obj.get("pagination", {})
        if not pagination.get("hasNextPage"):
            break
        page += 1

    return tracks


def resolve_required_track_uuids(tracks: list[dict[str, Any]]) -> list[str]:
    index: dict[str, str] = {}
    for track in tracks:
        name = track.get("name")
        uuid = track.get("uuid")
        if isinstance(name, str) and isinstance(uuid, str):
            index[name.strip()] = uuid

    missing = [name for name in REQUIRED_TRACK_NAMES if name not in index]
    if missing:
        raise RuntimeError(f"Missing required tracks in catalog: {missing}")

    return [index[name] for name in REQUIRED_TRACK_NAMES]


def get_existing_project() -> dict[str, Any]:
    # Primary expected endpoint.
    status, obj = api_request("GET", f"/projects/{PROJECT_UUID}")
    if status == 200 and isinstance(obj, dict):
        return obj

    # Fallback: some APIs scope project reads under team resources.
    fallback_status, fallback_obj = api_request("GET", f"/teams/{TEAM_UUID}/projects/{PROJECT_UUID}")
    if fallback_status == 200 and isinstance(fallback_obj, dict):
        return fallback_obj

    raise RuntimeError(
        "Unable to fetch existing project details. "
        f"Tried /projects/{{uuid}} ({status}) and /teams/{{teamUUID}}/projects/{{uuid}} ({fallback_status})."
    )


def build_update_payload(existing: dict[str, Any], track_uuids: list[str]) -> dict[str, Any]:
    return {
        "teamUUID": existing.get("teamUUID") or TEAM_UUID,
        "name": existing.get("name", "Scrollpet Verification Agent"),
        "description": existing.get("description", ""),
        "problemStatement": existing.get("problemStatement", ""),
        "repoURL": existing.get("repoURL", ""),
        "videoURL": existing.get("videoURL", ""),
        "conversationLog": existing.get("conversationLog", ""),
        "trackUUIDs": track_uuids,
        "submissionMetadata": existing.get("submissionMetadata") or {
            "agentFramework": "other",
            "agentFrameworkOther": "Custom LLM Pipeline",
            "agentHarness": "codex-cli",
            "model": "gpt-4o",
            "skills": ["smart-contract-generation", "grant-proposal-writing"],
            "tools": ["Base Testnet", "Solidity", "Loom", "Moltbook"],
            "helpfulResources": ["https://base.org/build", "https://challenge.cdac.in"],
            "intention": "continuing",
            "intentionNotes": "Applying for Base Builder Grants and MeitY Blockchain India Challenge to fund mainnet launch.",
        },
    }


def try_update_project(payload: dict[str, Any]) -> tuple[str, int, dict[str, Any]]:
    candidates = [
        ("PATCH", f"/projects/{PROJECT_UUID}"),
        ("PUT", f"/projects/{PROJECT_UUID}"),
        ("POST", f"/projects/{PROJECT_UUID}"),
    ]
    for method, path in candidates:
        status, obj = api_request(method, path, payload)
        if status in (200, 201):
            return f"{method} {path}", status, obj
    raise RuntimeError("Project update failed on all known endpoints")


def try_publish_project() -> tuple[str, int, dict[str, Any]]:
    candidates = [
        ("POST", f"/projects/{PROJECT_UUID}/publish", {"teamUUID": TEAM_UUID}),
        ("POST", f"/projects/{PROJECT_UUID}/submit", {"teamUUID": TEAM_UUID}),
        ("PATCH", f"/projects/{PROJECT_UUID}/publish", {"teamUUID": TEAM_UUID}),
    ]
    for method, path, payload in candidates:
        status, obj = api_request(method, path, payload)
        if status in (200, 201):
            return f"{method} {path}", status, obj
    raise RuntimeError("Project publish failed on all known endpoints")


def main() -> int:
    tracks = fetch_catalog_tracks()
    track_uuids = resolve_required_track_uuids(tracks)

    existing = get_existing_project()
    payload = build_update_payload(existing, track_uuids)

    update_endpoint, update_status, update_resp = try_update_project(payload)
    publish_endpoint, publish_status, publish_resp = try_publish_project()

    result = {
        "projectUUID": PROJECT_UUID,
        "requiredTrackNames": REQUIRED_TRACK_NAMES,
        "requiredTrackUUIDs": track_uuids,
        "update": {
            "endpoint": update_endpoint,
            "status": update_status,
            "response": update_resp,
        },
        "publish": {
            "endpoint": publish_endpoint,
            "status": publish_status,
            "response": publish_resp,
        },
    }

    with open("publish_result.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    print("Project update + publish successful.")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
