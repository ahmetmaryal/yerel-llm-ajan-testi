select(
  ((.telemetry.last_stop_reason == "error") and (((.telemetry.agent_error // "") | contains("exceeds the context window")) | not))
  or ((.system.mem_psi_some_avg10 // 0) > 3)
  or ((.system.mem_available_mib // 99999) < 5000)
) | input_filename
