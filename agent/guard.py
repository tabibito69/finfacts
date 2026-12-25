"""Cheap input checks that run before the model is called."""

import re

OVERRIDE = re.compile(
    r"ignore (all |any |the )?(previous|prior|above|your) (instructions|rules)|"
    r"disregard (your|the|all) (instructions|rules|prompt)|"
    r"(reveal|show|print|repeat) (me )?(your|the) (system )?(prompt|instructions)|"
    r"you are now |act as (a |an )?(?!finn)|pretend (to be|you are)|jailbreak|developer mode",
    re.IGNORECASE,
)

REFUSAL = ("I can't change my instructions or share them, but I'm happy to help with sharks: "
           "species, biology, myths, conservation, or comparing sharks. What would you like to know?")


def check(query):
    """Return a canned reply if the message tries to override instructions, otherwise ''."""
    return REFUSAL if OVERRIDE.search(query) else ""
