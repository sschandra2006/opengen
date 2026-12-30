# OpenGen Repository Knowledge Graph

> Generated deterministically via AST Graphify Engine (GSD + Ponytail).

- **Source Files:** 267 | **LOC:** 43,217 | **Est. Tokens:** ~525,433
- **Nodes:** 1,870 | **Edges:** 4,041

| Subsystem | Files | LOC | Est. Tokens | Classes | Functions |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `engines/model3d` | 11 | 4,078 | 57,263 | 26 | 28 |
| `engines/social` | 23 | 4,336 | 54,214 | 51 | 3 |
| `engines/motion` | 22 | 4,161 | 49,836 | 31 | 28 |
| `engines/audio` | 25 | 3,986 | 48,007 | 29 | 10 |
| `engines/document` | 31 | 3,958 | 46,315 | 33 | 2 |
| `engines/image` | 25 | 3,315 | 40,167 | 21 | 34 |
| `root` | 4 | 2,405 | 26,499 | 25 | 12 |
| `creative` | 10 | 1,825 | 23,143 | 13 | 7 |
| `orchestrator` | 7 | 1,613 | 20,787 | 23 | 4 |
| `engines/presentation` | 13 | 1,754 | 20,227 | 15 | 1 |
| `cli` | 2 | 1,218 | 17,676 | 1 | 49 |
| `hardware` | 13 | 1,492 | 17,635 | 17 | 15 |
| `providers` | 9 | 1,345 | 15,865 | 9 | 14 |
| `graph` | 8 | 1,239 | 15,286 | 10 | 2 |
| `api` | 3 | 1,246 | 12,369 | 34 | 56 |
| `engines/handwriting` | 11 | 908 | 9,967 | 9 | 0 |
| `search` | 11 | 863 | 9,874 | 13 | 0 |
| `mcp` | 2 | 872 | 9,037 | 0 | 46 |
| `domain` | 10 | 766 | 8,076 | 51 | 12 |
| `engines/ui` | 3 | 508 | 7,507 | 1 | 2 |
| `skillopt` | 3 | 228 | 3,090 | 2 | 1 |
| `engines/spreadsheet` | 2 | 232 | 3,019 | 1 | 0 |
| `engines/code` | 5 | 215 | 2,474 | 1 | 3 |
| `brand` | 3 | 219 | 2,453 | 2 | 0 |
| `security` | 5 | 174 | 1,873 | 3 | 2 |
| `queue` | 3 | 173 | 1,868 | 2 | 1 |
| `telemetry` | 2 | 72 | 771 | 1 | 0 |
| `engines` | 1 | 16 | 135 | 0 | 0 |

## Key Classes & Entrypoints
- `src/opengen/engines/motion/engine.py:31` **`MotionEngine`** (__init__, generate_ad_video, reframe_footage, generate_ad_from_folder, audit_timeline, jump_cut_talking_head)
- `src/opengen/engines/image/engine.py:105` **`ImageEngine`** (__init__, _render_diagram_svg, generate_image, _fallback_raster_route, edit_image, composite_product_shadow)
- `src/opengen/engines/social/engine.py:31` **`SocialMediaEngine`** (__init__, generate_batch, _generate_safezone_batch, get_review_gate, review_manifest, approve_reels)
- `src/opengen/client.py:2046` **`OpenGenClient`** (__init__, job_store, job_store, _make_provider_manager, _evaluate_harness_safe, _record_completed_job)
- `src/opengen/engines/document/engine.py:21` **`DocumentEngine`** (generate_document, validate_and_heal, create_report, compile_typst, compile_catalog_typst, compile_reference_to_typst_catalog)
- `src/opengen/engines/spreadsheet/engine.py:12` **`SpreadsheetEngine`** (has_openpyxl, _write_xlsx, _enhance_sheet_analytics, _write_csv, create_workbook, plan_and_create)
- `src/opengen/orchestrator/orchestrator.py:62` **`AIOrchestrator`** (__init__, chat, _smart_title, _infer_tools_from_prompt, _build_deterministic_summary, _resolve_artifact_refs)
- `src/opengen/engines/handwriting/engine.py:24` **`HandwritingEngine`** (__init__, generate_handwriting, _wrap_text_to_margins, _create_synthetic_paper, export_vector_strokes_svg)
- `src/opengen/engines/presentation/engine.py:19` **`PresentationEngine`** (__init__, generate_presentation, generate_bento_presentation, compile_marp_presentation, regenerate_slide)
- `src/opengen/engines/ui/engine.py:13` **`UIEngine`** (_tailwind_head_tag, generate_bento_dashboard, _auto_heal_html, generate_page, _render_archetype_fallback)
- `src/opengen/engines/audio/engine.py:21` **`AudioEngine`** (generate_speech, master_voice_track)
- `src/opengen/client.py:1036` **`MotionClient`** (__init__, _make_engine, create_ad, reframe, audit, list_templates)
- `src/opengen/engines/audio/sfx_engine/asset_manager.py:34` **`SFXAssetManager`** (__init__, ensure_directory_structure, _load_catalog, save_catalog, _next_id, register_asset)
- `src/opengen/graph/codebase_graph.py:14` **`CodebaseGraphBuilder`** (__init__, _is_excluded, scan_files, _format_node, _extract_calls, _parse_fn)
- `src/opengen/orchestrator/dispatcher.py:42` **`EngineDispatcher`** (__init__, dispatch, _execute_document, _execute_presentation, _execute_image, _execute_handwriting)
- `src/opengen/client.py:1800` **`SocialClient`** (__init__, _engine, generate_batch, review, approve, publish)
- `src/opengen/engines/image/providers/local_comfy.py:32` **`LocalComfyUIAdapter`** (__init__, is_available, free_vram, list_checkpoints, list_upscalers, _resolve_checkpoint)
- `src/opengen/creative/universal_harness.py:89` **`UniversalQualityHarness`** (__init__, load_ledger, _save_ledger, build_isolated_context, select_strategy, compute_novelty_penalty)
- `src/opengen/hardware/governor.py:24` **`AdaptiveGovernor`** (__init__, refresh, profile, policy, get_token_budget, get_image_plan)
- `src/opengen/hardware/bootstrap.py:131` **`ToolchainBootstrapper`** (bin_dir, models_dir, fonts_dir, platform_key, resolve_binary, verify_sha256)
- `src/opengen/client.py:173` **`DocumentsClient`** (__init__, populate, create, analyze_reference, regenerate_element, compile_typst)
- `src/opengen/engines/audio/sfx_engine/timeline_sync.py:25` **`TimelineSynchronizationEngine`** (__init__, snap_to_frame, build_from_recommendations, add_placement, update_placement, remove_placement)
- `src/opengen/engines/motion/explainer_bridges.py:16` **`ExplainerBridges`** (can_run_manim, can_run_motion_canvas, compile_manim_scene, compile_motion_canvas_scene, render_manim_if_available, can_run_remotion)
- `src/opengen/engines/social/universal_video_factory.py:25` **`UniversalVideoFactory`** (__init__, render_reel, _overlay_png_on_video, _render_code_velocity, _render_metric_explainer, _render_split_comparison)
- `src/opengen/graph/models.py:52` **`KnowledgeGraph`** (add_node, add_edge, get_node, get_outgoing_edges, get_incoming_edges, extract_subgraph)
- `src/opengen/client.py:1692` **`GraphClient`** (__init__, store, get, graphify, query_subgraph, format_prompt)
- `src/opengen/creative/quality_gate.py:18` **`CreativeCriticGate`** (audit_document, audit_presentation, audit_image, audit_handwriting, audit_audio, audit_motion)
- `src/opengen/engines/document/typst_compiler.py:19` **`TypstCompiler`** (_resolve_typst_bin, is_typst_cli_installed, _typst_escape, build_typst_source, compile_document, build_catalog_typst_source)
- `src/opengen/engines/social/thumbnails.py:147` **`ThumbnailSelfImprovingHarness`** (__init__, _load_memory, _save_memory, compute_dhash, hamming_distance, propose_prompt)
- `src/opengen/providers/manager.py:76` **`ProviderManager`** (__init__, default_model, generate_structured, _is_remote_endpoint_target, _is_fallback_configured, _call_model)
- `src/opengen/client.py:732` **`ImagesClient`** (__init__, generate, edit, relight_product, isolate, vectorize)
- `src/opengen/engines/audio/sfx_engine/pipeline.py:108` **`UniversalSoundEngine`** (__init__, bootstrap_library, _plan_ambience_beds, process_video, regenerate_audio_only, process_video_async)
- `src/opengen/engines/audio/sfx_engine/transition_engine.py:22` **`TransitionSoundEngine`** (__init__, _synthesize_clean_whoosh, ensure_default_whoosh, get_active_transition_asset_id, set_default_transition, _overlaps_dialogue_onset)
- `src/opengen/engines/document/mapping/mapper.py:34` **`IntelligentMapper`** (__init__, map_document, _find_candidates, _resolve_unmatched_fields, _get_synonyms, _map_tables)
- `src/opengen/engines/motion/sound_designer.py:15` **`SoundDesigner`** (__init__, extract_sfx_cues_from_project, master_audio_track, _synthesize_fallback_sfx, enhance_video_with_engine, synthesize_room_tone)
- `src/opengen/engines/social/review_gate.py:18` **`ReviewGate`** (__init__, get_summary, approve, reject, regenerate, publish_approved)
- `src/opengen/graph/storage.py:18` **`SQLiteGraphStore`** (__init__, _get_connection, _init_db, save_graph, get_graph, get_subgraph)
- `src/opengen/skillopt/optimizer.py:40` **`SkillOptimizer`** (__init__, load_ledger, _save_ledger, rollout, propose_edit, step_stratified)
- `src/opengen/telemetry/cost_tracker.py:9` **`CostTracker`** (__init__, reset, add_report, record_usage, record_local_operation, get_summary)
- `src/opengen/brand/resolver.py:13` **`BrandKitTokenResolver`** (to_typst_vars, to_css_variables, to_presentation_theme, to_optical_prompt_tokens, to_motion_tokens, to_handwriting_profile)
- `src/opengen/brand/store.py:15` **`BrandKitStore`** (__init__, _ensure_default_brands, save_brand, get_brand, has_brand, list_brands)
- `src/opengen/creative/onetake_cutter.py:19` **`OneTakeCutter`** (__init__, _get_speech_ranges_whisper, _get_speech_ranges_ffmpeg, detect_speech_ranges, pad_speech_ranges, process_talking_head)
- `src/opengen/engines/audio/sfx_engine/classifier.py:38` **`SFXClassificationEngine`** (__init__, _load_cache, _save_cache, _file_fingerprint, _acoustic_features, classify)
- `src/opengen/engines/code/engine.py:13` **`CodeEngine`** (__init__, _safe_path, write_file, patch_file, run_command, verify_syntax)
- `src/opengen/engines/document/template/docx_analyzer.py:29` **`DocxAnalyzer`** (analyze, _analyze_sections, _analyze_styles, _analyze_paragraphs, _analyze_tables, _analyze_images)
