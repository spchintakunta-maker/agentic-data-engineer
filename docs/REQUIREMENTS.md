# Requirement coverage

Statuses distinguish implemented behavior from unverified external integrations. Paths are machine-checked by scripts/validate_catalog.py.

| ID | Requirement | Status | Verification |
|---|---|---|---|
| R01 | Complete specialist hierarchy | Implemented | ToolTests.test_all_agent_tools_and_skills_exist |
| R02 | Scoped skill loading | Implemented | StateTests.test_packet_scopes_skills |
| R03 | Adaptive coordinator and profiles | Implemented; heuristic initial routing | StateTests.test_route_and_restart; StateTests.test_direct_specialist_retains_gates |
| R04 | Architect section ownership | Implemented contracts and sequential coordination | ToolTests.test_every_profile_has_mandatory_stages |
| R05 | Code and metadata discovery separation | Implemented | ExtendedTests.test_metadata_discovery_has_no_source_read; ToolTests.test_metadata_rejects_rows |
| R06 | Generated code and configuration files | Implemented project workspace | ExtendedTests.test_workspace_write_read_syntax_and_history; ExtendedTests.test_export_preserves_actual_generated_files |
| R07 | Schema/data/cross-table validation roles | Implemented roles and bounded generic checks | CheckTests.test_quality_detects_duplicates_and_orphans |
| R08 | Repeated incremental and recovery checks | Implemented synthetic SQLite contract | CheckTests.test_real_multirun_suite; ExtendedTests.test_completed_fixture_snapshots_are_immutable |
| R09 | Tests can detect defects | Implemented selected mutation checks | CheckTests.test_mutation_insert_only_fails; CheckTests.test_mutation_missing_version_guard_fails |
| R10 | Per-agent evaluation and bounded revisions | Implemented; semantic quality not broadly validated | ExtendedTests.test_revision_budget_stops_at_three |
| R11 | Project dashboard and agent statuses | Implemented | HTTPTests.test_static_ui; manual browser verification |
| R12 | CLI and UI share questions and answers | Implemented | HTTPTests.test_ui_cli_share_state; StateTests.test_single_answer_and_memory |
| R13 | Chunked anchored draft review | Implemented | StateTests.test_review_batch_is_inert_until_submit; ExtendedTests.test_unicode_review_offsets |
| R14 | Submit batch then revise | Implemented | StateTests.test_feedback_requires_response_and_human_resolution |
| R15 | Exact-version approval and invalidation | Implemented conservative invalidation | StateTests.test_change_invalidates_gate_and_downstream; StateTests.test_review_same_text_new_version_is_stale |
| R16 | Human-only managed-tool approval boundary | Implemented within broker; external host requires sandbox | StateTests.test_read_only_worker_cannot_approve |
| R17 | Resumable sequential workflow | Implemented | StateTests.test_lease_and_single_worker; StateTests.test_pause_recover_invalidates_old_worker |
| R18 | Run until human gate | Implemented | ExtendedTests.test_full_workflow_with_scripted_model_stops_at_each_gate |
| R19 | Artifact and documentation writers | Implemented contracts and runtime records | catalog validation; StateTests.test_provider_scripted_loop_and_evidence |
| R20 | Project memory and approved lessons | Implemented exact role scope | StateTests.test_scoped_lesson_promotion |
| R21 | Harness-neutral execution | Implemented JSON bridge; native clients not tested | StateTests.test_packet_scopes_skills; StateTests.test_lease_and_single_worker |
| R22 | Open and closed model integration | Implemented two protocol adapters; hosted calls unverified | AdapterHTTPTests.test_both_wire_protocols |
| R23 | Loopback Host and Origin checks for browser requests | Implemented | HTTPTests.test_loopback_origin_denials |
| R24 | Protected paths and read limits | Implemented | ToolTests.test_discovery_path_boundaries |
| R25 | No automatic commits/push/deploy | Implemented by absence of such tools | catalog validation; managed tool allowlists |
| R26 | Reviewable export and publication package | Implemented | StateTests.test_export_does_not_include_capability; ExtendedTests.test_export_preserves_actual_generated_files |
| R27 | Production warehouse validation | External integration required | Explicitly unverified; no production execution claims |
| R28 | Profile changes, derived projects and standalone ask mode | Implemented CLI actions | ProfileTests.test_profile_change_restarts_gates; ProfileTests.test_derived_project_never_inherits_approval; ProfileTests.test_standalone_ask_has_no_tools_or_project |
| R29 | Live model quality and universal provider behavior | Not established | Benchmark runner and 11 starter cases. Live quality is unverified. |
