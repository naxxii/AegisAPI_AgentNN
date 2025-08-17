# Put all artifacts for *today* under BACKUPS_CURRENT (date-scoped by postMidnightJob)
LB_WORKSPACE_EXPORT="${BACKUPS_CURRENT}/workspace_export"
CSV_EXPORT_DIR="${BACKUPS_CURRENT}/csv_export"
CSV_SKIP_COMPRESSION="${CSV_SKIP_COMPRESSION:-false}"   # set true via TWS var if you want

logInfo "Workaround: Using BACKUPS_CURRENT=${BACKUPS_CURRENT}"
logInfo "Workaround: LB_WORKSPACE_EXPORT=${LB_WORKSPACE_EXPORT}"
logInfo "Workaround: CSV_EXPORT_DIR=${CSV_EXPORT_DIR}"

# Create (and clean) just today's subfolders to avoid mixing runs
mkdir -p "${LB_WORKSPACE_EXPORT}" "${CSV_EXPORT_DIR}"
rm -rf "${LB_WORKSPACE_EXPORT:?}/"* "${CSV_EXPORT_DIR:?}/"* 2>/dev/null || true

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

# Step 3: export CSVs (must be a different folder than workspace_export)
logInfo "Workaround Step 3 - realiti -e ${CSV_EXPORT_DIR} (skip-compression=${CSV_SKIP_COMPRESSION})"
if [[ "${CSV_SKIP_COMPRESSION}" == "true" ]]; then
  realiti -e "${CSV_EXPORT_DIR}" --skip-compression | tee -a "${LOG_FILE}"
else
  realiti -e "${CSV_EXPORT_DIR}" | tee -a "${LOG_FILE}"
fi
if [[ ${PIPESTATUS[0]} -ne 0 ]]; then
  logError "CSV export failed. Abort."
  exit 1
fi

# Step 4: redeploy (empties the LB DB)
logInfo "Workaround Step 4 - realiti -d nostro yes"
realiti -d nostro yes | tee -a "${LOG_FILE}"
if [[ ${PIPESTATUS[0]} -ne 0 ]]; then
  logError "Redeploy (empty DB) failed. Abort."
  exit 1
fi

# Step 5: import CSVs back (database ends up compacted)
logInfo "Workaround Step 5 - realiti -i ${CSV_EXPORT_DIR} yes"
realiti -i "${CSV_EXPORT_DIR}" yes | tee -a "${LOG_FILE}"
if [[ ${PIPESTATUS[0]} -ne 0 ]]; then
  logError "CSV import failed. Abort."
  exit 1
fi

logInfo "Vendor compaction workaround completed successfully."