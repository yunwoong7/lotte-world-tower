"""Frame-accurate order of the 66-second architectural film at 24 fps."""
FPS = 24
SOURCE_FRAMES = 1152
INSERTS = (
    (102, "foundation-film.mp4", 168),
    (628, "crown-film.mp4", 168),
)
CODA_FILENAME = "afterglow-film.mp4"
CODA_FRAMES = 96
PROGRAM_FRAMES = SOURCE_FRAMES + sum(length for _, _, length in INSERTS) + CODA_FRAMES
CODA_START = PROGRAM_FRAMES - CODA_FRAMES + 1


def program_frame(source_frame):
    return source_frame + sum(length for after, _, length in INSERTS if after < source_frame)
