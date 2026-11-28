"""What gets generated: short storyboards for the sub-1-minute demo of our Reddit daily game (Willowvale, a cozy
animal town), built around the game's real features: the Community Night Festival, the habitat garden and its
wildlife, the Home Designer, daily errands, travel between towns and the new night lighting.

Each storyboard is three shots generated separately with the same character and style description, so we can ask
whether a video model keeps the same character, place and state from shot to shot (cross-shot consistency), on top
of whether each clip is stable on its own (within-shot consistency) and whether animals move like real animals.
These are intro and transition shots: the demo itself must show real gameplay footage (hackathon rule).
"""

STYLE = ("Cozy hand-painted 2D village seen from a slightly raised three-quarter view, warm colours, soft light, "
         "gentle film grain, no real brands, no extra text unless asked.")
HERO = ("Mira, a small round fox character with orange fur, a white-tipped tail, a green knitted scarf and a "
        "straw hat with a red ribbon")

# Each shot: (shot id, what happens). The full prompt is HERO + STYLE + shot text, so every shot shares the same
# description word for word: any drift between shots comes from the model, not from the prompt.
STORYBOARDS = [
    dict(id="SB1", name="Community Night Festival", criteria=["Reddity", "Daily Content"],
         carry="Mira's lilac lantern with a paw symbol is the same lantern in all three shots; the sign reads 10 / 30, then 11 / 30.",
         shots=[("1", "At night in the village square, fireflies glow; Mira holds a lilac paper lantern with a white paw symbol. A wooden sign reads '10 / 30 LANTERNS'."),
                ("2", "Mira lets go of the lilac paper lantern with a white paw symbol; it rises slowly into the night sky among other floating lanterns. The wooden sign now reads '11 / 30 LANTERNS'."),
                ("3", "The night sky above the village is full of floating paper lanterns, the lilac one with a white paw symbol among them, and soft fireworks burst overhead while Mira watches.")]),
    dict(id="SB2", name="Habitat garden wildlife", criteria=["Delightful UX", "Polish"],
         carry="The same garden layout (lily pond, stone bird bath, log pile) in every shot; each animal moves the way the real animal does.",
         shots=[("1", "A cottage garden with a small lily pond, a stone bird bath and a log pile. A green frog sits on a lily pad, then hops into the water with a small splash; ripples spread."),
                ("2", "The same cottage garden with the lily pond, stone bird bath and log pile. A mallard duck paddles across the lily pond, leaving a gentle wake; a songbird lands on the bird bath and dips its beak."),
                ("3", "The same cottage garden at dusk with the lily pond, stone bird bath and log pile. A hedgehog snuffles out from under the log pile and walks low along the grass with short quick steps; Mira watches from the doorstep.")]),
    dict(id="SB3", name="Home Designer", criteria=["Polish", "Delightful UX"],
         carry="Same cottage shape, door and windows; only the wall colour changes, then the inside shows the same window.",
         shots=[("1", "Mira stands outside her small cottage with pale blue walls, a red door and two round windows."),
                ("2", "The same small cottage with a red door and two round windows is now painted sunny yellow; Mira admires it."),
                ("3", "Inside the yellow cottage, by the same two round windows, Mira places a green armchair next to a small bookshelf.")]),
    dict(id="SB4", name="Daily errands", criteria=["Daily Content", "Delightful UX"],
         carry="The errands card in the corner counts 1 / 3, 2 / 3, 3 / 3; the same rabbit neighbour and the same crop beds.",
         shots=[("1", "Mira hands a brown parcel to a rabbit neighbour at a garden gate. A small card in the top-right corner reads 'ERRANDS 1 / 3'."),
                ("2", "Mira waters a row of three vegetable beds with a green watering can. The card in the top-right corner reads 'ERRANDS 2 / 3'."),
                ("3", "Mira gives a bunch of yellow flowers to the same rabbit neighbour, who smiles. The card in the top-right corner reads 'ERRANDS 3 / 3'.")]),
    dict(id="SB5", name="Travel between towns", criteria=["Delightful UX", "Reddity"],
         carry="Mira looks the same in three different towns; each town keeps its own light (fireflies, sky lanterns, cherry petals).",
         shots=[("1", "Mira waves from the window of a small green bus leaving a village of thatched cottages where fireflies drift."),
                ("2", "Mira steps off the small green bus into a lantern-lit town of red-roofed houses where sky lanterns rise between the rooftops."),
                ("3", "Mira walks up a hill path lined with pink cherry trees; glowing petals drift around her and the small green bus waits below.")]),
    dict(id="SB6", name="Same street, day to night", criteria=["Polish", "Daily Content"],
         carry="Only the light changes: the houses, the lamp posts and the bench stay in the same places; at night the lamps and windows glow.",
         shots=[("1", "A quiet village street with three houses (blue, yellow, green), two lamp posts and a wooden bench in the morning sun; Mira sits on the bench."),
                ("2", "The same village street with the blue, yellow and green houses, two lamp posts and the wooden bench at sunset, orange light; Mira sits on the bench."),
                ("3", "The same village street at night: the two lamp posts cast pools of light, the house windows glow and fireflies drift; Mira sits on the wooden bench.")]),
]

# A real-world control: if a model fails here too, the problem is not the cartoon style.
CONTROL = dict(id="C1", prompt=("Static close-up of a plain wooden table in a quiet, well-lit room. A pair of hands claps "
                                "exactly three times, slowly, then rests on the table. No music, no speech."))


def clips(cfg):
    """Every clip to make, per model. kind: shot (storyboard), repeat (same seed again), reseed (new seed), control.

    Optional config keys shrink the set when credits are short: storyboards (which to make), repeat_on (which
    storyboards get repeats of shot 1), web_app (no seed box: one "generate again" repeat instead of two) and
    control (false drops the hands-clapping clips)."""
    keep = set(cfg.get("storyboards") or [s["id"] for s in STORYBOARDS])
    rep_on = set(cfg.get("repeat_on") or keep)
    out = []
    for sb in STORYBOARDS:
        if sb["id"] not in keep:
            continue
        for sid, text in sb["shots"]:
            prompt = f"{HERO}. {text} {STYLE}"
            out.append(dict(cid=f"{sb['id']}-{sid}", sb=sb["id"], shot=sid, kind="shot", prompt=prompt, seed=cfg["seed"]))
        if sb["id"] not in rep_on:
            continue
        # repeatability on shot 1: same prompt + same seed, and same prompt + a different seed
        p1 = f"{HERO}. {sb['shots'][0][1]} {STYLE}"
        out.append(dict(cid=f"{sb['id']}-1r", sb=sb["id"], shot="1", kind="repeat", prompt=p1, seed=cfg["seed"]))
        if not cfg.get("web_app"):
            out.append(dict(cid=f"{sb['id']}-1s", sb=sb["id"], shot="1", kind="reseed", prompt=p1, seed=cfg["seed"] + 1))
    if cfg.get("control", True):
        for r in range(2):
            out.append(dict(cid=f"C1-{r}", sb="C1", shot="1", kind="control", prompt=CONTROL["prompt"], seed=cfg["seed"] + r))
    return out


SB_BY_ID = {s["id"]: s for s in STORYBOARDS}
