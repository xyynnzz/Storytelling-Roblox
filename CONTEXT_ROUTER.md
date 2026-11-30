# Smart Context Router v1 (manual routing policy)
Read only the task row, then relevant callers and tests; expand when dependencies require it.
| Task | Files |
|---|---|
| V10.1 navigation, support and collisions | scripts/navigation.py, interactions.py (move and validate), adegan.py (Aktor.pos and view_state), test_interactions_v101.py |
| V10.1 seat alignment and prop continuity | scripts/interactions.py, film.py (scene compilation), adegan.py (draw_rig and props), test_interactions_v101.py |
| V10.1 Interaction Director and showcase | SKILL.md (Interaction Director), references/interaksi-v101.md, templates/showcase-v10.1/ |
| V10 animation timing and layers | scripts/animation.py, adegan.py (Aktor and events), test_animation_v10.py |
| Character rig and compatibility | scripts/tokoh.py, sideview.py, test_motion_v8.py, test_sideview_all.py |
| Animation Director or showcase | SKILL.md (V10 section), references/format-adegan.md (layer animasi V10), templates/showcase-v10/ |
| V11 shot planning, dialogue and QC | scripts/cinematic.py, test_cinematic_v11.py, references/kamera-v11.md |
| V11 bounding boxes and image composition | scripts/camera_geometry.py, adegan.py (Aktor.state, _render_view), stik.py (Cam and Canvas) |
| Camera transitions and delivery | scripts/camera_transitions.py, film.py (raw, camera_timeline), render.py, templates/showcase-v11/ |
| Legacy camera | scripts/adegan.py (_build_camera and cam_at), film.py, references/kamera.md |
| Maps | scripts/dunia.py, living.py, lobby_world.py, mountain.py, dance_world.py, city_forest.py, crowd.py, wildlife.py |
| Props | scripts/benda.py, props_v96.py, custom_assets.py, adegan.py; references/dynamic-assets.md |
| V12 kebijakan VO resmi, lembar rekaman dan matching | scripts/voiceover.py, scripts/audio_timeline.py (prepare), scripts/film.py, references/audio-v12.md, SKILL.md (V12) |
| V12 voice identity, providers and performance | assets/audio/voices.json, scripts/voice_v12.py, references/audio-v12.md |
| V12 sample clock, lips and subtitles | scripts/audio_timeline.py, subtitles_v12.py, film.py (actor_mouth and caption), adegan.py (Aktor.draw), references/audio-master-timeline-v12.schema.json |
| V12 sound design, mixing and delivery | scripts/mix_v12.py, audio.py, render.py, test_audio_v12.py, templates/showcase-v12/ |
| V13 fixed timestep, collision, materials and replay | scripts/physics_v13.py, scripts/test_physics_v13.py, references/physics-v13.md |
| V13 action, navigation, vehicle and physical events | scripts/director_v13.py, scripts/interactions.py, scripts/adegan.py (Aktor.pos and prop_position), scripts/quality_v13.py |
| V13 camera, audio and showcase | scripts/adegan.py (physics beats), scripts/mix_v12.py (physical events), templates/showcase-v13/ |
| V13.1 Phase 1 scale and visual audit | references/visual-quality-v13.1.md, scripts/world_scale.py, scripts/adegan.py (scale_mode and cabin aperture), scripts/test_world_scale.py, templates/preview-v13.1/, templates/preview-v13.1-r2/ |
| V13.1 Phase 2 movement, gaze and acting | references/visual-quality-v13.1.md (Phase 2), scripts/animation_polish.py, scripts/adegan.py (_animation_polish), scripts/test_animation_polish.py, templates/preview-v13.1-phase2/ |
| V13.1 Phase 3 grip, seating and handoffs | references/visual-quality-v13.1.md (Phase 3), scripts/interaction_polish.py, scripts/interactions.py (seat and object_action), scripts/director_v13.py (contact_prop, drink and vehicle_transfer), scripts/test_interaction_polish.py, templates/preview-v13.1-phase3/ |
| V13.1 Phase 3 R2 arm hinge and mirroring | references/visual-quality-v13.1.md (Phase 3 R2), scripts/arm_rig.py, scripts/tokoh.py (_arm), scripts/sideview.py (arm), scripts/adegan.py (draw_rig), scripts/test_arm_rig.py, templates/preview-v13.1-phase3-r2/ |
| V13.1 Phase 5 comic effects and audio cues | references/comic-effects.md, references/comic-effects.schema.json, scripts/comic_fx.py, scripts/adegan.py (_render_view), scripts/mix_v12.py (cues_for), scripts/test_comic_fx.py, templates/preview-v13.1-phase5/ |
| V13.1 Phase 5.1 persistent cast | references/character-creator.md, scripts/character_registry.py, scripts/character_creator.py, scripts/character_preview.py, scripts/test_character_registry.py, templates/preview-v13.1-phase5.1/ |
| V13.1 Phase 6 Animated Comic Camera | references/comic-camera.md, scripts/comic_camera.py, scripts/cinematic.py, scripts/camera_transitions.py, scripts/test_comic_camera.py, templates/preview-v13.1-phase6/ |
| V13.1 Phase 7 integrated delivery | references/visual-quality-v13.1.md, templates/showcase-v13.1/, scripts/test_interaction_polish.py, scripts/quality_v13.py |
| Audio | scripts/audio.py, timing.py, film.py |
| Render | scripts/render.py, film.py, media.py |
| Script schema | references/format-adegan.md, templates/ |
Paths without scripts/ prefix in a row refer to scripts/. This is a documentation policy, not an automated retrieval service.
