"""Prompt pro base model (Prelude 9B): systémová instrukce a zpráva uživatele zabalené do dokumentu,
který model jen doplňuje. Text instrukce a vstupu je beze změny stejný jako u ostatních modelů."""
LANGS = {'en': 'English', 'cs': 'Czech', 'sk': 'Slovak', 'pl': 'Polish', 'de': 'German', 'es': 'Spanish', 'fr': 'French', 'it': 'Italian'}
HEAD = {'en': 'Personality', 'cs': 'Osobnost', 'sk': 'Osobnosť', 'pl': 'Osobowość', 'de': 'Persönlichkeit', 'es': 'Personalidad', 'fr': 'Personnalité', 'it': 'Personalità'}

def build(system, user, lang='en'):
    return ("ASTROLOGY CONSULTATION ARCHIVE\n\n"
            "=== Brief given to the astrologer ===\n" + system.strip() + "\n\n"
            "=== Client request ===\n" + user.strip() + "\n\n"
            "=== Natal chart interpretation (" + LANGS[lang] + ", 400-600 words) ===\n\n"
            "## " + HEAD[lang] + "\n\n")

STOP = ["\n=== ", "===", "ASTROLOGY CONSULTATION ARCHIVE", "\nDate of birth:", "\n\n\n\n"]
