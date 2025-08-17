#!/bin/bash

# Put all artifacts for *today* under BACKUPS_CURRENT (date-scoped by postMidnightJob)
BACKUPS_CURRENT=$(realpath "${BACKUPS_CURRENT}")  # Resolve symlink (e.g., /appbkp/backups/ccurrent -> /appbkp/backups/2025-08-15)
LB_WORKSPACE_EXPORT="${BACKUPS_CURRENT}/workspace_export"
DATED_DIR="${BACKUPS_CURRENT}/$(date +%Y-%m-%d)"
CSV_SKIP_COMPRESSION="${CSV_SKIP_COMPRESSION:-false}"   # set true via TWS var if you want

logInfo "Workaround: Using BACKUPS_CURRENT=${BACKUPS_CURRENT} (resolved from /appbkp/backups/ccurrent)"
logInfo "Workaround: LB_WORKSPACE_EXPORT=${LB_WORKSPACE_EXPORT}"
logInfo "Workaround: Expected DATED_DIR for export=${DATED_DIR}"

# Check if BACKUPS_CURRENT exists
if [[ ! -d "${BACKUPS_CURRENT}" ]]; then
  logError "BACKUPS_CURRENT (${BACKUPS_CURRENT}) does not exist or is not a directory"
  exit 1
fi

# Create (and clean) just today's subfolders to avoid mixing runs
mkdir -p "${LB_WORKSPACE_EXPORT}" "${BACKUPS_CURRENT}"
rm -rf "${LB_WORKSPACE_EXPORT:?}/"* 2>/dev/null || true

# Step 1: importer must be stopped (your script already did this above, but double-safe)
logInfo "Workaround Step 1 - ensuring reallitimporter is stopped"
supervisorctl stop reallitimporter:* || {
  logError "Failed to stop reallitimporter"
  exit 1
}

# Step 2: export LB workspace (for manual restore if needed)
logInfo "Workaround Step 2 - lb export-workspace --overwrite /Maize ${LB_WORKSPACE_EXPORT}"
lb export-workspace --overwrite /Maize "${LB_WORKSPACE_EXPORT}" | tee -a "${LOG_FILE}"
if [[ ${PIPESTATUS[0]} -ne 0 ]]; then
  logError "Workspace export failed. Abort."
  exit 1
fi

# Step 3: export CSVs directly to BACKUPS_CURRENT (creates dated dir inside)
logInfo "Workaround Step 3 - realiti -e ${BACKUPS_CURRENT} (skip-compression=${CSV_SKIP_COMPRESSION})"
if [[ "${CSV_SKIP_COMPRESSION}" == "true" ]]; then
  realiti -e "${BACKUPS_CURRENT}" --skip-compression | tee -a "${LOG_FILE}"
else
  realiti -e "${BACKUPS_CURRENT}" | tee -a "${LOG_FILE}"
fi
if [[ ${PIPESTATUS[0]} -ne 0 ]]; then
  logError "CSV export failed. Abort."
  exit 1
fi

# Step 3.1: Move contents from DATED_DIR to BACKUPS_CURRENT and verify
logInfo "Workaround Step 3.1 - Checking contents of ${DATED_DIR} before move"
CHECKSUM_FILE_BEFORE="${BACKUPS_CURRENT}/checksums_before.txt"
: > "${CHECKSUM_FILE_BEFORE}"  # Clear or create checksum file
if [[ -d "${DATED_DIR}" && "$(ls -A "${DATED_DIR}")" ]]; then
  find "${DATED_DIR}" -maxdepth 1 -type f -exec sha256sum {} \; | sort >> "${CHECKSUM_FILE_BEFORE}" 2>/dev/null
  logInfo "CSV files in ${DATED_DIR}:"
  ls -l "${DATED_DIR}" | tee -a "${LOG_FILE}"
else
  logInfo "No files found in ${DATED_DIR}"
fi

logInfo "Moving contents from ${DATED_DIR} to ${BACKUPS_CURRENT}"
if [[ -d "${DATED_DIR}" && "$(ls -A "${DATED_DIR}")" ]]; then
  mv "${DATED_DIR}"/* "${BACKUPS_CURRENT}/" 2>/dev/null || {
    logError "Failed to move contents from ${DATED_DIR} to ${BACKUPS_CURRENT}"
    exit 1
  }
fi

# Verify after move
CHECKSUM_FILE_AFTER="${BACKUPS_CURRENT}/checksums_after.txt"
: > "${CHECKSUM_FILE_AFTER}"  # Clear or create checksum file
find "${BACKUPS_CURRENT}" -maxdepth 1 -type f -not -name "checksums_*.txt" -exec sha256sum {} \; | sort >> "${CHECKSUM_FILE_AFTER}" 2>/dev/null
logInfo "Files in ${BACKUPS_CURRENT} after move:"
ls -l "${BACKUPS_CURRENT}" | tee -a "${LOG_FILE}"

if ! diff "${CHECKSUM_FILE_BEFORE}" "${CHECKSUM_FILE_AFTER}" >/dev/null 2>&1; then
  logError "Checksum mismatch after moving files to ${BACKUPS_CURRENT}. Differences:"
  diff "${CHECKSUM_FILE_BEFORE}" "${CHECKSUM_FILE_AFTER}" | tee -a "${LOG_FILE}"
  exit 1
else
  logInfo "Checksum verification passed. Files moved successfully."
fi

# Delete empty DATED_DIR
if [[ -d "${DATED_DIR}" ]]; then
  if [[ -z "$(find "${DATED_DIR}" -type f)" ]]; then
    logInfo "DATED_DIR is empty after move. Deleting it."
    rm -rf "${DATED_DIR}" 2>/dev/null || logError "Failed to delete empty ${DATED_DIR}"
  else
    logWarning "DATED_DIR still contains files. Skipping deletion."
  fi
else
  logInfo "DATED_DIR does not exist. No deletion needed."
fi

# Step 4: redeploy (empties the LB DB)
logInfo "Workaround Step 4 - realiti -d nostro yes"
realiti -d nostro yes | tee -a "${LOG_FILE}"
if [[ ${PIPESTATUS[0]} -ne 0 ]]; then
  logError "Redeploy (empty DB) failed. Abort."
  exit 1
fi

# Step 5: import CSVs back (now directly from BACKUPS_CURRENT, database ends up compacted)
logInfo "Workaround Step 5 - realiti -i ${BACKUPS_CURRENT} yes"
realiti -i "${BACKUPS_CURRENT}" yes | tee -a "${LOG_FILE}"
if [[ ${PIPESTATUS[0]} -ne 0 ]]; then
  logError "CSV import failed. Abort."
  exit 1
fi

logInfo "Vendor compaction workaround completed successfully."