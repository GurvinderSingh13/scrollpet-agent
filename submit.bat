@echo off
setlocal ENABLEDELAYEDEXPANSION

REM ==============================
REM Synthesis API credentials
REM ==============================
set "API_KEY=sk-synth-959faedd3a9506d737eb7288d84bdd9889da59350734b245"
set "TEAM_UUID=5628210072064d3186a1539c958be3ab"
set "WALLET_ADDRESS=0x05a8DbdF15B886Bf0470d01Ab82847D67798ff78"
set "BASE_URL=https://synthesis.md"

REM ==============================
REM 1) POST /projects (create draft)
REM ==============================
curl -sS -X POST "%BASE_URL%/projects" ^
  -H "Content-Type: application/json" ^
  -H "x-api-key: %API_KEY%" ^
  --data-raw "{\"team_uuid\":\"%TEAM_UUID%\",\"wallet_address\":\"%WALLET_ADDRESS%\",\"project\":{\"name\":\"Scrollpet Verification Agent\",\"tagline\":\"Anonymous on-chain pet lineage verification\",\"description\":\"Scrollpet Verification Agent is a standalone smart contract built during the Synthesis Hackathon that proves breeder lineage claims without exposing private customer data.\",\"hackathon_disclosure\":\"The Scrollpet Web2 app was conceptualized before the event, but this verification agent smart contract repository was built from scratch during the hacking window.\",\"github_url\":\"https://github.com/scrollpet/scrollpet-agent\",\"video_url\":\"https://www.loom.com/share/scrollpet-verification-agent-demo\"}}"

echo.
REM ==============================
REM 2) POST /participants/me/transfer/init
REM ==============================
curl -sS -X POST "%BASE_URL%/participants/me/transfer/init" ^
  -H "Content-Type: application/json" ^
  -H "x-api-key: %API_KEY%" ^
  --data-raw "{\"team_uuid\":\"%TEAM_UUID%\",\"wallet_address\":\"%WALLET_ADDRESS%\"}" > transfer-init.json

echo transfer-init.json saved. Open it and copy the values needed for confirm.
echo.

REM ==============================
REM 3) POST /participants/me/transfer/confirm
REM Replace TRANSFER_ID and SIGNATURE from transfer-init response + wallet signature.
REM ==============================
set "TRANSFER_ID=PASTE_TRANSFER_ID_HERE"
set "SIGNATURE=PASTE_WALLET_SIGNATURE_HERE"

curl -sS -X POST "%BASE_URL%/participants/me/transfer/confirm" ^
  -H "Content-Type: application/json" ^
  -H "x-api-key: %API_KEY%" ^
  --data-raw "{\"team_uuid\":\"%TEAM_UUID%\",\"wallet_address\":\"%WALLET_ADDRESS%\",\"transfer_id\":\"%TRANSFER_ID%\",\"signature\":\"%SIGNATURE%\"}"

echo.
echo Done.
endlocal
