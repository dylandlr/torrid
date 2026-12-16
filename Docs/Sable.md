# Sable    /    gaze and beard

Use [the local viewer](../Previews/Sable/index.html) to compare the two playable characters with the original concept drawings and the previous Windows game. The Compare tab contains matched screenshots taken from the game. A horizontal slider reveals the same pose from the earlier Loom or Kohl build. The [Enamel study](Enamel.md) continues this work with a repair of the mouth seam.

## Construction

The shared 4K sclera surface places the limbal falloff, capillaries and corner pigment in local eye coordinates. The new pupil aim rotates the existing lens, iris and cornea on each facial shape. Feathering brings the motion back to zero toward the corners. The lacrimal tissue is fitted between the lids and recedes during closure. The shader uses a warmer iris tint from the original 4K stroma map. The unlit eye texture is available [here](../Art/Player/Sable/VeilBase.png).

Brine has 6,403 extra curved beard strands including 1,018 silver hairs. These follow triangle displacements on the existing animated face. The chin uses the covered scan boundary as an additional attachment surface. The new Whisker section has 64,030 vertices and 51,224 triangles. The game shows less silver than the Blender scene, especially in the shadow below the jaw.

This fitting retains the 4K skin, eyelids, hair, leather and woven materials. The other surfaces include older assets, vertex pigment and surface shaders. The very close views revealed stretched faces bridging the lips during speech. Use Enamel for dialogue.

## Rebuild

1. Preserve [Kohl](Kohl.md) and the Loom maps. Use Tools/sable_veins.py to generate the sclera texture.
2. In Blender background mode run Tools/sable.py, Tools/sable_bind.py and Tools/kohl_validate.py with -- Sable. Run Tools/kohl_stage.py with -- Brine --sable --render and -- Marl --sable --render separately. The saved studios use external relative map paths. Keep the folder structure intact.
3. Use Tools/ImportSable.ps1 and Tools/PackageSable.ps1 after the project and editor builds. Imported FBX hashes are pinned. Fork the asset name before changing an existing imported shape.
4. Run Tools/test_player_sable.py --edition Brine and repeat for Marl. Use --loupe, --collar, and --film separately. Add --scratch for disposable numbered still sequences. Run Tools/verify_sable.py --archived to verify the staged copy against its original executable hash and input assets. Tools/sable_sheets.py makes the boards and Tools/sable_comparison.py aligns the recording with Loom.
