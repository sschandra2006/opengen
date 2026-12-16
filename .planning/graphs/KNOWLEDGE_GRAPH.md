# OpenGen Repository Knowledge Graph

> Generated deterministically via AST Graphify Engine (GSD + Ponytail).

- **Source Files:** 229 | **LOC:** 34,283 | **Est. Tokens:** ~408,594
- **Nodes:** 1,589 | **Edges:** 3,387

| Subsystem | Files | LOC | Est. Tokens | Classes | Functions |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `engines/social` | 23 | 4,244 | 52,919 | 51 | 3 |
| `engines/audio` | 23 | 3,899 | 47,030 | 27 | 10 |
| `engines/document` | 30 | 3,897 | 45,614 | 32 | 2 |
| `engines/motion` | 17 | 2,626 | 31,464 | 28 | 0 |
| `engines/image` | 19 | 2,082 | 25,858 | 19 | 3 |
| `root` | 4 | 2,308 | 25,334 | 24 | 8 |
| `creative` | 10 | 1,825 | 23,141 | 13 | 7 |
| `engines/presentation` | 13 | 1,745 | 20,131 | 15 | 1 |
| `orchestrator` | 7 | 1,541 | 19,665 | 23 | 4 |
| `graph` | 8 | 1,234 | 15,247 | 10 | 2 |
| `cli` | 2 | 964 | 13,956 | 1 | 46 |
| `hardware` | 11 | 1,116 | 13,177 | 14 | 8 |
| `api` | 3 | 1,246 | 12,369 | 34 | 56 |
| `engines/handwriting` | 11 | 908 | 9,967 | 9 | 0 |
| `providers` | 5 | 907 | 9,915 | 1 | 8 |
| `mcp` | 2 | 846 | 8,763 | 0 | 44 |
| `domain` | 10 | 701 | 7,362 | 50 | 9 |
| `search` | 9 | 644 | 6,965 | 9 | 0 |
| `engines/ui` | 3 | 452 | 6,740 | 1 | 2 |
| `skillopt` | 3 | 227 | 3,061 | 2 | 1 |
| `engines/spreadsheet` | 2 | 222 | 2,880 | 1 | 0 |
| `brand` | 3 | 219 | 2,453 | 2 | 0 |
| `security` | 5 | 174 | 1,873 | 3 | 2 |
| `queue` | 3 | 168 | 1,804 | 2 | 1 |
| `telemetry` | 2 | 72 | 771 | 1 | 0 |
| `engines` | 1 | 16 | 135 | 0 | 0 |

## Key Classes & Entrypoints
- `src/opengen/engines/motion/engine.py:31` **`MotionEngine`** (__init__, generate_ad_video, reframe_footage, generate_ad_from_folder, audit_timeline, jump_cut_talking_head)
- `src/opengen/engines/image/engine.py:81` **`ImageEngine`** (__init__, generate_image, _fallback_raster_route, edit_image, composite_product_shadow, isolate_product)
- `src/opengen/engines/social/engine.py:31` **`SocialMediaEngine`** (__init__, generate_batch, _generate_safezone_batch, get_review_gate, review_manifest, approve_reels)
- `src/opengen/client.py:1987` **`OpenGenClient`** (__init__, job_store, job_store, _make_provider_manager, _evaluate_harness_safe, _record_completed_job)
- `src/opengen/engines/document/engine.py:21` **`DocumentEngine`** (generate_document, validate_and_heal, create_report, compile_typst, compile_catalog_typst, compile_reference_to_typst_catalog)
- `src/opengen/engines/spreadsheet/engine.py:12` **`SpreadsheetEngine`** (has_openpyxl, _write_xlsx, _enhance_sheet_analytics, _write_csv, create_workbook, plan_and_create)
- `src/opengen/orchestrator/orchestrator.py:62` **`AIOrchestrator`** (__init__, chat, _smart_title, _infer_tools_from_prompt, _build_deterministic_summary, _resolve_artifact_refs)
- `src/opengen/engines/handwriting/engine.py:24` **`HandwritingEngine`** (__init__, generate_handwriting, _wrap_text_to_margins, _create_synthetic_paper, export_vector_strokes_svg)
- `src/opengen/engines/presentation/engine.py:19` **`PresentationEngine`** (__init__, generate_presentation, generate_bento_presentation, compile_marp_presentation, regenerate_slide)
- `src/opengen/engines/ui/engine.py:13` **`UIEngine`** (generate_bento_dashboard, _auto_heal_html, generate_page, _render_archetype_fallback)
- `src/opengen/engines/audio/engine.py:21` **`AudioEngine`** (generate_speech, master_voice_track)
- `src/opengen/client.py:1027` **`MotionClient`** (__init__, _make_engine, create_ad, reframe, audit, list_templates)
- `src/opengen/engines/audio/sfx_engine/asset_manager.py:34` **`SFXAssetManager`** (__init__, ensure_directory_structure, _load_catalog, save_catalog, _next_id, register_asset)
- `src/opengen/graph/codebase_graph.py:14` **`CodebaseGraphBuilder`** (__init__, _is_excluded, scan_files, _format_node, _extract_calls, _parse_fn)
- `src/opengen/client.py:1791` **`SocialClient`** (__init__, _engine, generate_batch, review, approve, publish)
- `src/opengen/orchestrator/dispatcher.py:42` **`EngineDispatcher`** (__init__, dispatch, _execute_document, _execute_presentation, _execute_image, _execute_handwriting)
- `src/opengen/creative/universal_harness.py:89` **`UniversalQualityHarness`** (__init__, load_ledger, _save_ledger, build_isolated_context, select_strategy, compute_novelty_penalty)
- `src/opengen/engines/image/providers/local_comfy.py:32` **`LocalComfyUIAdapter`** (__init__, is_available, free_vram, list_checkpoints, _resolve_checkpoint, _native_latent_dims)
- `src/opengen/hardware/governor.py:24` **`AdaptiveGovernor`** (__init__, refresh, profile, policy, get_token_budget, get_image_plan)
- `src/opengen/client.py:173` **`DocumentsClient`** (__init__, populate, create, analyze_reference, regenerate_element, compile_typst)
- `src/opengen/engines/audio/sfx_engine/timeline_sync.py:25` **`TimelineSynchronizationEngine`** (__init__, snap_to_frame, build_from_recommendations, add_placement, update_placement, remove_placement)
- `src/opengen/graph/models.py:52` **`KnowledgeGraph`** (add_node, add_edge, get_node, get_outgoing_edges, get_incoming_edges, extract_subgraph)
- `src/opengen/hardware/bootstrap.py:68` **`ToolchainBootstrapper`** (bin_dir, models_dir, platform_key, resolve_binary, verify_sha256, plan_install)
- `src/opengen/providers/manager.py:76` **`ProviderManager`** (__init__, default_model, generate_structured, _is_remote_endpoint_target, _is_fallback_configured, _is_fallback_configured)
- `src/opengen/client.py:1683` **`GraphClient`** (__init__, store, get, graphify, query_subgraph, format_prompt)
- `src/opengen/creative/quality_gate.py:18` **`CreativeCriticGate`** (audit_document, audit_presentation, audit_image, audit_handwriting, audit_audio, audit_motion)
- `src/opengen/engines/document/typst_compiler.py:19` **`TypstCompiler`** (_resolve_typst_bin, is_typst_cli_installed, _typst_escape, build_typst_source, compile_document, build_catalog_typst_source)
- `src/opengen/engines/motion/explainer_bridges.py:16` **`ExplainerBridges`** (can_run_manim, can_run_motion_canvas, compile_manim_scene, compile_motion_canvas_scene, render_manim_if_available, can_run_remotion)
- `src/opengen/engines/social/thumbnails.py:147` **`ThumbnailSelfImprovingHarness`** (__init__, _load_memory, _save_memory, compute_dhash, hamming_distance, propose_prompt)
- `src/opengen/client.py:723` **`ImagesClient`** (__init__, generate, edit, relight_product, isolate, vectorize)
- `src/opengen/engines/audio/sfx_engine/pipeline.py:108` **`UniversalSoundEngine`** (__init__, bootstrap_library, _plan_ambience_beds, process_video, regenerate_audio_only, process_video_async)
- `src/opengen/engines/audio/sfx_engine/transition_engine.py:22` **`TransitionSoundEngine`** (__init__, _synthesize_clean_whoosh, ensure_default_whoosh, get_active_transition_asset_id, set_default_transition, _overlaps_dialogue_onset)
- `src/opengen/engines/document/mapping/mapper.py:34` **`IntelligentMapper`** (__init__, map_document, _find_candidates, _resolve_unmatched_fields, _get_synonyms, _map_tables)
- `src/opengen/engines/motion/sound_designer.py:15` **`SoundDesigner`** (__init__, extract_sfx_cues_from_project, master_audio_track, _synthesize_fallback_sfx, enhance_video_with_engine, synthesize_room_tone)
- `src/opengen/engines/social/review_gate.py:18` **`ReviewGate`** (__init__, get_summary, approve, reject, regenerate, publish_approved)
- `src/opengen/engines/social/universal_video_factory.py:25` **`UniversalVideoFactory`** (__init__, render_reel, _overlay_png_on_video, _render_code_velocity, _render_metric_explainer, _render_split_comparison)
- `src/opengen/graph/storage.py:17` **`SQLiteGraphStore`** (__init__, _get_connection, _init_db, save_graph, get_graph, get_subgraph)
- `src/opengen/skillopt/optimizer.py:39` **`SkillOptimizer`** (__init__, load_ledger, _save_ledger, rollout, propose_edit, step_stratified)
- `src/opengen/telemetry/cost_tracker.py:9` **`CostTracker`** (__init__, reset, add_report, record_usage, record_local_operation, get_summary)
- `src/opengen/brand/resolver.py:13` **`BrandKitTokenResolver`** (to_typst_vars, to_css_variables, to_presentation_theme, to_optical_prompt_tokens, to_motion_tokens, to_handwriting_profile)
- `src/opengen/brand/store.py:15` **`BrandKitStore`** (__init__, _ensure_default_brands, save_brand, get_brand, has_brand, list_brands)
- `src/opengen/creative/onetake_cutter.py:19` **`OneTakeCutter`** (__init__, _get_speech_ranges_whisper, _get_speech_ranges_ffmpeg, detect_speech_ranges, pad_speech_ranges, process_talking_head)
- `src/opengen/engines/audio/sfx_engine/classifier.py:38` **`SFXClassificationEngine`** (__init__, _load_cache, _save_cache, _file_fingerprint, _acoustic_features, classify)
- `src/opengen/engines/document/template/docx_analyzer.py:29` **`DocxAnalyzer`** (analyze, _analyze_sections, _analyze_styles, _analyze_paragraphs, _analyze_tables, _analyze_images)
- `src/opengen/engines/motion/adapter.py:20` **`MotionSubprocessAdapter`** (__init__, is_bun_available, is_ffmpeg_available, render_project, _render_pill_and_ass, _generate_synthetic_video)
