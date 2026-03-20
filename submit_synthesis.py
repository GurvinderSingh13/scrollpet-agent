#!/usr/bin/env python3
"""Submit a Synthesis hackathon project draft and perform ERC-8004 transfer."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any

BASE_URL = "https://synthesis.md"


def api_request(
    method: str,
    path: str,
    *,
    api_key: str | None = None,
    payload: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]]:
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(f"{BASE_URL}{path}", data=data, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8")
        try:
            parsed = json.loads(body) if body else {}
        except json.JSONDecodeError:
            parsed = {"raw": body}
        return err.code, parsed


def fetch_tracks() -> list[dict[str, Any]]:
    page = 1
    tracks: list[dict[str, Any]] = []

    while True:
        status, obj = api_request("GET", f"/catalog?page={page}&limit=50")
        if status != 200:
            raise RuntimeError(f"GET /catalog failed (status={status}): {obj}")

        items = obj.get("items", [])
        if not isinstance(items, list):
            raise RuntimeError("Unexpected /catalog response format: missing items list")
        tracks.extend(items)

        pagination = obj.get("pagination", {})
        if not pagination.get("hasNextPage"):
            break
        page += 1

    return tracks


def select_track_uuids(tracks: list[dict[str, Any]]) -> list[str]:
    selected: list[str] = []
    for track in tracks:
        name = str(track.get("name", "")).lower()
        company = str(track.get("company", "")).lower()
        slug = str(track.get("slug", "")).lower()

        if "synthesis open track" in name or "base" in name or "base" in company or "base" in slug:
            uuid = track.get("uuid")
            if isinstance(uuid, str) and uuid not in selected:
                selected.append(uuid)

    if not selected:
        raise RuntimeError("No matching track UUIDs found for open/base criteria")

    return selected


def run_submission(api_key: str, team_uuid: str, wallet_address: str) -> dict[str, Any]:
    tracks = fetch_tracks()
    track_uuids = select_track_uuids(tracks)

    create_payload = {
        "teamUUID": team_uuid,
        "name": "Scrollpet Verification Agent",
        "description": "A decentralized trust framework for the pet industry utilizing AI Agents and Layer-2 blockchain (Base) to enable privacy-preserving 'Lineage Handshakes'.",
        "problemStatement": "The Indian pet industry suffers from rampant consumer fraud and unverified breeding due to easily forged paper pedigrees. Ethical breeders refuse digital registries because it exposes their private customer data. Scrollpet allows them to prove lineage cryptographically without doxxing their business databases.",
        "repoURL": "https://github.com/GurvinderSingh13/scrollpet-agent.git",
        "videoURL": "https://www.loom.com/share/05c3926a1f2f4bfd977ff8c7518b9ef1",
        "conversationLog": "https://github.com/GurvinderSingh13/scrollpet-agent/blob/main/AGENTS.md",
        "trackUUIDs": track_uuids,
        "submissionMetadata": {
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

    project_status, project_resp = api_request(
        "POST",
        "/projects",
        api_key=api_key,
        payload=create_payload,
    )

    transfer_status = None
    transfer_resp: dict[str, Any] | None = None
    confirm_status = None
    confirm_resp: dict[str, Any] | None = None

    if project_status in (200, 201):
        transfer_status, transfer_resp = api_request(
            "POST",
            "/participants/me/transfer/init",
            api_key=api_key,
            payload={"walletAddress": wallet_address},
        )

        if transfer_status in (200, 201):
            token = transfer_resp.get("token") if transfer_resp else None
            if not token:
                token = transfer_resp.get("transferToken") if transfer_resp else None
            if not token:
                token = transfer_resp.get("transfer_token") if transfer_resp else None

            if token:
                confirm_status, confirm_resp = api_request(
                    "POST",
                    "/participants/me/transfer/confirm",
                    api_key=api_key,
                    payload={"token": token},
                )
            else:
                confirm_status = -1
                confirm_resp = {"error": "Missing transfer token in init response", "response": transfer_resp}

    return {
        "matchedTrackUUIDs": track_uuids,
        "project": {"status": project_status, "response": project_resp},
        "transferInit": {"status": transfer_status, "response": transfer_resp},
        "transferConfirm": {"status": confirm_status, "response": confirm_resp},
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-key", default=os.getenv("SYNTHESIS_API_KEY"))
    parser.add_argument("--team-uuid", default=os.getenv("SYNTHESIS_TEAM_UUID"))
    parser.add_argument("--wallet-address", default=os.getenv("SYNTHESIS_WALLET_ADDRESS"))
    parser.add_argument("--output", default="submission_result.json")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if not args.api_key:
        print("Missing API key. Set --api-key or SYNTHESIS_API_KEY.", file=sys.stderr)
        return 2
    if not args.team_uuid:
        print("Missing team UUID. Set --team-uuid or SYNTHESIS_TEAM_UUID.", file=sys.stderr)
        return 2
    if not args.wallet_address:
        print("Missing wallet address. Set --wallet-address or SYNTHESIS_WALLET_ADDRESS.", file=sys.stderr)
        return 2

    try:
        result = run_submission(args.api_key, args.team_uuid, args.wallet_address)
    except Exception as exc:  # intentional top-level catch for CLI reporting
        print(f"Submission failed: {exc}", file=sys.stderr)
        return 1

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    print(f"Wrote submission result to {args.output}")
    print(json.dumps(
        {
            "project_status": result["project"]["status"],
            "transfer_init_status": result["transferInit"]["status"],
            "transfer_confirm_status": result["transferConfirm"]["status"],
        },
        indent=2,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
