# Adding and checking your own HD upscales

The fork loads its HD images from the `hd/` folder next to the game. Everything stored there
replaces the respective 8-bit image. Your own upscales are therefore only a question of folder
names and file names.

## Layout

    hd/backgrounds/NNNN_name.png              background of a room
    hd/costumes/LFLF_NNNN_AKOS_NNNN_aframe_N.png   costume, NNNN = room, AKOS = costume number
    hd/objects/NNNN_name_NNNN.png             room object
    hd/objects_layers/NNNN_name_NNNN.png      object layer
    hd/fonts/                                 fonts

The names match the extraction (`nutcracker sputm room decode`), so your own
upscales can be used without renaming.

## Check instead of guessing

    python3 scripts/validate_hd_mod.py --dir /pfad/zu/meinem/hd
    python3 scripts/validate_hd_mod.py --dir /pfad/zu/meinem/hd --referenz release/linux/hd

Folder names, file names, PNG format and readability are checked. With `--referenz`, the check
also reports which files are missing compared to the complete set, i.e. whether the mod is
complete. Exit code 0 means: no errors.

## Scales

The background is upscaled by a factor of 4 (640x480 becomes 2560x1920), costumes and
objects likewise 4x. A different factor works as long as all images of a room have the
same factor; mixed does not work.

## If an image is missing

If an image is missing in the HD folder, the engine draws the 8-bit version at that spot. That is
not an error, but the fallback. Only what is missing in the original too is really missing.
