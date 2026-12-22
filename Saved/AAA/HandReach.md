# Hand reach: why the Atelier layer faded to zero, and the fix (claude/oakum, not built yet)

Cause (Source/Torrid/PlayerRigger.inl, Atelier layer): one weight drove the whole hand chain,
`Want=(1-Move)*(1-GestureWeight)`. F3 reach is body gesture 3 (Which==12 -> Current=3), which drives GestureWeight to 1,
so the hand layer, fingers included, eased to 0 for the whole reach: no curl, thumb or release from the Atelier clip
while reaching, in third person (Legs) and first person (HandStudy::Draw uses the same weight).

Fix: two weights. AtelierWeight (wrist, hand_X) keeps the old rule, so the arm and wrist follow BodyReach /
BodyExamine. AtelierFingers (the 30 digit bones) = (1-Move)*max(1-GestureWeight, reach weight): the fingers stay on
through the reach (gesture 3) and still give way to inspection (gesture 4, F7), whose BodyExamine clip has its own
finger pose, and to walking. First-person arms use the same split. Log line now:
"ATELIER layer <frame> wrist <w> fingers <f> gesture <g> time <t>".

Clips: A_Rigger_Atelier_Sef and _Mara are already in Content/Workshop/Player/OakumLeather (and Oakum).

Test plan (needs the unreal slot and a free GPU; not run yet):
1. Build (compile-only first), then Tools/Play OakumLeather.cmd variants with -AtelierHands=Sef and -AtelierHands=Mara.
2. Third person (F6 twice for the front view) and first person: hold F3 (reach) and F7 (inspect) while standing.
   Expect: during F3 the log shows wrist ~0 and fingers ~1; during F7 both ~0; walking both -> 0; standing both -> 1.
3. Check visually per clip: wrist angle follows the reach, finger curl and thumb from the Atelier clip, release when
   F3 ends (fingers ease back over ~0.5 s, no snap), glove cuff contact with the sleeve at full reach.
4. Rerun Codex's checks: Tools/OakumMotion/Verify.py, Panels.py and Closest.py (Codex's last run: all clear).
