#!/usr/bin/env bash
set -euo pipefail

# Automates Kavel Bittensor testnet deployment once the `owner` coldkey is funded.
# Uses the verified btcli v11.3.17 commands and the local `Kavel` hotkeys.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BTCLI="${ROOT_DIR}/.venv/bin/btcli"
NETWORK="${BT_NETWORK:-test}"
HOTKEY="${HOTKEY_NAME:-Kavel}"
FUND_AMOUNT="${FUND_AMOUNT:-5}"

OWNER_WALLET="owner"
VALIDATOR_WALLET="validator"
MINER_WALLET="miner"
VALIDATOR_COLDKEY="5G4mEsjx99kZWAPaczwiwUXPPrfKJNE32qoh7xHj5Nz31CeA"
MINER_COLDKEY="5ELrXRXDkpGkU4oR1WBDc2Sb9n4VLV6YszqwEHipBkFNMPC4"

echo "==> Checking owner balance on '${NETWORK}'..."
"${BTCLI}" -n "${NETWORK}" wallet balance -w "${OWNER_WALLET}"

echo "==> Funding validator and miner coldkeys (${FUND_AMOUNT} TAO each)..."
"${BTCLI}" -n "${NETWORK}" wallet transfer -w "${OWNER_WALLET}" --dest "${VALIDATOR_COLDKEY}" --amount "${FUND_AMOUNT}"
"${BTCLI}" -n "${NETWORK}" wallet transfer -w "${OWNER_WALLET}" --dest "${MINER_COLDKEY}" --amount "${FUND_AMOUNT}"

echo "==> Registering new subnet on '${NETWORK}'..."
"${BTCLI}" -n "${NETWORK}" tx register-subnet -w "${OWNER_WALLET}" -H "${HOTKEY}"

read -r -p "Enter the assigned NetUID printed above: " NETUID
if [[ -z "${NETUID}" ]]; then
  echo "No NetUID provided; exiting." >&2
  exit 1
fi

echo "==> Activating subnet ${NETUID} (note: chain activation delay may apply)..."
"${BTCLI}" -n "${NETWORK}" tx start-call -w "${OWNER_WALLET}" -H "${HOTKEY}" --netuid "${NETUID}"

echo "==> Registering validator and miner hotkeys on subnet ${NETUID}..."
"${BTCLI}" -n "${NETWORK}" tx burned-register -w "${VALIDATOR_WALLET}" -H "${HOTKEY}" --netuid "${NETUID}"
"${BTCLI}" -n "${NETWORK}" tx burned-register -w "${MINER_WALLET}" -H "${HOTKEY}" --netuid "${NETUID}"

echo "==> Verifying registrations..."
"${BTCLI}" -n "${NETWORK}" wallet registrations -w "${VALIDATOR_WALLET}"
"${BTCLI}" -n "${NETWORK}" wallet registrations -w "${MINER_WALLET}"

if [[ -f "${ROOT_DIR}/.env" ]]; then
  if grep -q "^BT_NETUID=" "${ROOT_DIR}/.env"; then
    sed -i "s/^BT_NETUID=.*/BT_NETUID=${NETUID}/" "${ROOT_DIR}/.env"
  else
    echo "BT_NETUID=${NETUID}" >> "${ROOT_DIR}/.env"
  fi
  echo "==> Updated BT_NETUID=${NETUID} in .env"
fi

echo "==> Done! Subnet ${NETUID} is registered and wallets are wired."
