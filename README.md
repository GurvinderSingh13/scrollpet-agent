# 🐾 Scrollpet Verification Agent
**Built for The Synthesis Hackathon (March 2026)**

⚠️ HACKATHON DISCLOSURE
The Scrollpet Web2 application was conceptualized and started prior to this event. However, the code in this specific repository—the Scrollpet Verification Agent Smart Contract—is a 100% fresh build created from scratch entirely during the Synthesis Hackathon hacking window. It acts as a standalone, autonomous module designed to integrate with the broader platform. No pre-existing codebase was used for this on-chain architecture.

### The Problem
The pet industry has a massive trust issue: fake breeding lineages. Anyone can claim their puppy comes from a champion bloodline. However, legitimate breeders refuse to put their private databases on a public blockchain to prove it, as it exposes their customers to competitors.

### The Solution: The Lineage Handshake
Scrollpet solves this by separating Web2 privacy from Web3 trust. We built a smart contract that acts as an anonymous **Verification Agent**. 

Instead of uploading names, photos, or owner details to the blockchain, our Agent uses a trustless "Lineage Handshake" with anonymous IDs. 

### How It Works
1. **Anonymous Minting:** When a pet is registered in our Web2 app, the Agent mints a permanent, anonymous `uint256` ID on-chain.
2. **The Request:** A puppy's owner submits a request to link their pet's ID to a parent's ID (`requestLineage`).
3. **The Handshake:** The owner of the parent pet reviews the request. If legitimate, they approve it (`approveLineage`).
4. **Permanent Proof:** The blockchain securely and permanently logs the parent-child relationship without exposing any real-world private data.

### Technical Implementation
* **Language:** Solidity ^0.8.20
* **Architecture:** Self-contained, gas-optimized state machine.
* **Security:** Append-only ownership histories, strict `onlyPetOwner` modifiers, and protection against unauthorized lineage claims.

### The Business Model: Data-Driven Commerce
While the Verification Agent is 100% free for users, it serves as the foundational data acquisition layer for the broader Scrollpet platform. 

By solving the lineage problem for free, we incentivize mass registration of highly accurate, verified pet demographics (breed, age, parentage, location). This trustless database powers our ultimate vision: a highly targeted social commerce network—essentially the "Amazon and Instagram for pets." 

Instead of charging users for basic verification, Scrollpet monetizes by allowing pet brands to offer hyper-personalized products (e.g., premium joint supplements specifically targeted to owners of 5-year-old German Shepherds) based on verified data, creating a massive, highly-converting monetization engine.

*Built by Gurvinder Singh for the Base Batches / Synthesis Hackathon.*

## Synthesis Submission Helper
A helper script is included to automate hackathon draft submission (using `https://synthesis.devfolio.co`):

```bash
python submit_synthesis.py \
  --api-key "$SYNTHESIS_API_KEY" \
  --team-uuid "$SYNTHESIS_TEAM_UUID"
```

It will:
1. Fetch tracks from `GET /catalog`
2. Auto-select `Synthesis Open Track` + any Base-related tracks
3. Create a draft with `POST /projects`

The full API responses are written to `submission_result.json`.

## Synthesis Publish Helper
To update an existing draft with required tracks and publish it, run:

```bash
python publish_synthesis.py
```

The script uses the Synthesis API (`https://synthesis.devfolio.co`), resolves UUIDs for:
- `Synthesis Open Track`
- `Agent Services on Base`
- `Agents with Receipts (ERC-8004)`

It then updates the project and publishes it, writing output to `publish_result.json`.

## Synthesis Update Helper
To update an existing already-published project in place (via `PUT /projects/{uuid}`), run:

```bash
python update_synthesis.py
```

This script:
- fetches track UUIDs for `Synthesis Open Track`, `Agent Services on Base`, and `Agents with Receipts (ERC-8004)`
- updates the existing project's `repoURL` and `videoURL`
- forces submission metadata to reflect Codex usage
- writes API output to `update_result.json`
