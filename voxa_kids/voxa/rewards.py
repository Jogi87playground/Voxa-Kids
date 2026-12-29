"""Ulubiona nagroda dziecka (v0.5): zamiast gwiazdek pociągi, dinozaury, kotki, koparki albo własne zdjęcie.

Dzieci ze spektrum autyzmu często mają jedno silne zainteresowanie. Gdy na ekranie pojawia się
akurat ich koparka, łatwiej przełamać blokadę mowy. Wybór jest w profilu dziecka.
"""
REWARDS = {
    "stars": ("⭐ Gwiazdki", "⭐"),
    "trains": ("🚂 Pociągi", "🚂"),
    "dinos": ("🦖 Dinozaury", "🦖"),
    "cats": ("🐱 Kotki", "🐱"),
    "dogs": ("🐶 Pieski", "🐶"),
    "diggers": ("🚜 Koparki i traktory", "🚜"),
    "cars": ("🚗 Auta", "🚗"),
    "unicorns": ("🦄 Jednorożce", "🦄"),
    "butterflies": ("🦋 Motyle", "🦋"),
    "balls": ("⚽ Piłki", "⚽"),
    "photo": ("📷 Własne zdjęcie", "📷"),
}
DEFAULT_REWARD = "stars"


def reward_kind(child: dict) -> str:
    k = (child or {}).get("reward") or DEFAULT_REWARD
    if k == "photo" and not (child or {}).get("reward_photo"):
        return DEFAULT_REWARD
    return k if k in REWARDS else DEFAULT_REWARD


def reward_emoji(child: dict) -> str:
    return REWARDS[reward_kind(child)][1]
