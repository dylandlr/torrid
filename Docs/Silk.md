# Silk | Brine and Marl

Open [the comparison](../Previews/Silk/index.html) for the first fitting. Play from Builds/Silk/Windows using the named Brine and Marl launchers. Use O to inspect the character and hold [ or ] to swing the portrait camera. Release to center.

The Blender source starts with the Enamel head. Tools/silk.py runs silk_repairs, silk_brows, silk_hair and silk_fit in sequence. The repairs close 22 gaps for Brine and 16 for Marl. Contour fitting moves skin and attached geometry together across all expressions while preserving both eyes. The groom uses individual mesh strips, including 6,491 scalp hairs for Brine and 6,539 for Marl. The eyebrows have separate hairs and a fitted root layer. The earrings use metallic brass and glazed ceramic materials.

Run Tools/sable_bind.py -- --silk and Tools/kohl_validate.py -- Silk in Blender after exporting. Tools/ImportSilk.ps1 assigns the Unreal materials. Tools/PackageSilk.ps1 stages Windows. Tools/CheckSilk.ps1 -ReuseCaptures -Archived checks the preserved release against its own executable fingerprint. The studio files use linked maps and a separate lighting setup. Portrait, Port, Starboard, Loupe, Collar and Film are captured from the game.

At oblique angles the first fitting reveals overly heavy brows, bright beard strips and an overlap at Marl’s pendant. These are the targets for Flax. The groom follows bones and facial morphs. It has no independent physics. The source scan still limits the ear and skull profiles.

Kohl, Sable, Gait and Iris Windows stages were retired to free disk space. Their existing imagery and project sources remain available.
