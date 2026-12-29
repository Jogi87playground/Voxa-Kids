"""Wbudowane Historyjki Społeczne (Social Stories offline) – od 3 krótkich slajdów do 5 slajdów z pytaniem."""

STORY_VERSION = 1

DEFAULT_STORIES_CFG = {
    "ask_question": True,
}

# (poziom, tytuł, emoji, slajdy: [{text, emoji}], pytanie: {prompt, target, options: [{label, emoji}]})
BUILTIN_STORIES = [
    (
        1,
        "Gdy wokół jest za głośno",
        "🔇",
        [
            {"emoji": "🔊😣", "text": "Czasem w pokoju albo na dworze robi się bardzo głośno."},
            {"emoji": "🙌🎧", "text": "Mogę wtedy zakryć uszy dłońmi albo poprosić o słuchawki."},
            {"emoji": "🤍⏸️", "text": "Mówię lub pokazuję dorosłemu: „Za głośno, chcę przerwę”. Dorosły mi pomoże."},
        ],
        {
            "prompt": "Co mogę zrobić, gdy jest za głośno?",
            "target": "Poprosić o przerwę lub słuchawki",
            "options": [
                {"label": "Poprosić o przerwę lub słuchawki", "emoji": "🎧"},
                {"label": "Zjeść gorącą zupę", "emoji": "🍲"},
            ],
        },
    ),
    (
        1,
        "Mycie zębów krok po kroku",
        "🪥",
        [
            {"emoji": "🪥💧", "text": "Rano i wieczorem idę do łazienki umyć zęby."},
            {"emoji": "🫧🦷", "text": "Nakładam małą kropelkę pasty i delikatnie szczotkuję zęby z każdej strony."},
            {"emoji": "🥤💦", "text": "Płuczę buzię wodą i wypluwam wodę do umywalki."},
            {"emoji": "😊✨", "text": "Moje zęby są czyste i zdrowe!"},
        ],
        {
            "prompt": "Czym myjemy zęby?",
            "target": "Szczoteczką i pastą",
            "options": [
                {"label": "Szczoteczką i pastą", "emoji": "🪥"},
                {"label": "Kredkami", "emoji": "🖍️"},
                {"label": "Piłką", "emoji": "⚽"},
            ],
        },
    ),
    (
        2,
        "Gdy zmienia się plan dnia",
        "🔄",
        [
            {"emoji": "📋🙂", "text": "Lubię wiedzieć, co będziemy dzisiaj robić."},
            {"emoji": "🌧️🔄", "text": "Czasem plan się zmienia – na przykład pada deszcz i nie idziemy na plac zabaw."},
            {"emoji": "😮‍💨🤍", "text": "Mogę poczuć złość albo smutek. Robię wtedy spokojny, długi wydech."},
            {"emoji": "🧩🏠", "text": "Razem z dorosłym wybieramy inną fajną rzecz w domu. Zmiana jest bezpieczna."},
        ],
        {
            "prompt": "Co pomaga, gdy plan dnia się zmienia?",
            "target": "Spokojny wydech i nowy plan z dorosłym",
            "options": [
                {"label": "Spokojny wydech i nowy plan z dorosłym", "emoji": "🤍"},
                {"label": "Wyjście na deszcz bez butów", "emoji": "🌧️"},
                {"label": "Schowanie zegara", "emoji": "⏰"},
            ],
        },
    ),
    (
        2,
        "Czekam na swoją kolej",
        "🎲",
        [
            {"emoji": "🧒👧", "text": "Gdy bawimy się razem w grę albo na zjeżdżalni, bawimy się po kolei."},
            {"emoji": "⏳🙂", "text": "Najpierw jedzie inne dziecko, a ja spokojnie czekam na swoją kolej."},
            {"emoji": "👉🎲", "text": "Gdy tamto dziecko skończy, teraz jest moja kolej!"},
            {"emoji": "🤝😊", "text": "Dzięki czekaniu na kolej wszystkim dobrze się razem bawi."},
        ],
        {
            "prompt": "Co robię, gdy inne dziecko ma teraz swój ruch w grze?",
            "target": "Spokojnie czekam na swoją kolej",
            "options": [
                {"label": "Spokojnie czekam na swoją kolej", "emoji": "⏳"},
                {"label": "Idę spać w kurtce", "emoji": "🧥"},
                {"label": "Myję okna", "emoji": "🪟"},
            ],
        },
    ),
    (
        2,
        "Idziemy do fryzjera",
        "✂️",
        [
            {"emoji": "💇🪑", "text": "Włosy rosną każdego dnia. Czasem idziemy do fryzjera, żeby je skrócić."},
            {"emoji": "🧥💧", "text": "Siadam na dużym fotelu i dostaję pelerynkę, żeby włosy nie wpadały za koszulkę."},
            {"emoji": "✂️🙂", "text": "Nożyczki robią ciche „ciach, ciach”. Strzyżenie włosów nie boli."},
            {"emoji": "⏸️🗣️", "text": "Jeśli potrzebuję chwili przerwy, mogę powiedzieć lub pokazać „Przerwa”."},
            {"emoji": "🪞👏", "text": "Na koniec patrzę w lustro – mam wygodną, nową fryzurę!"},
        ],
        {
            "prompt": "Czy obcinanie włosów boli?",
            "target": "Nie boli – mogę też poprosić o przerwę",
            "options": [
                {"label": "Nie boli – mogę też poprosić o przerwę", "emoji": "🙂"},
                {"label": "Trzeba biegać po salonie", "emoji": "🏃"},
            ],
        },
    ),
    (
        3,
        "Wizyta u lekarza",
        "🩺",
        [
            {"emoji": "🏥👨‍👩‍👧", "text": "Idę z rodzicem do lekarza. Rodzic jest cały czas blisko mnie."},
            {"emoji": "🪑📖", "text": "W poczekalni chwilę czekamy, aż lekarz zaprosi nas do gabinetu."},
            {"emoji": "🩺👂", "text": "Lekarz przykłada słuchawkę do pleców i brzucha, żeby posłuchać, jak oddycham."},
            {"emoji": "😮🔦", "text": "Otwieram szeroko buzię i mówię „aaa”, a lekarz świeci małą latarką."},
            {"emoji": "🏠⭐", "text": "Po badaniu mówimy „Do widzenia” i wracamy razem do domu."},
        ],
        {
            "prompt": "Kto jest ze mną w gabinecie u lekarza?",
            "target": "Rodzic lub opiekun",
            "options": [
                {"label": "Rodzic lub opiekun", "emoji": "🤍"},
                {"label": "Strażak z wozem", "emoji": "🚒"},
                {"label": "Słoń z zoo", "emoji": "🐘"},
            ],
        },
    ),
    (
        3,
        "Zakupy z rodzicem w sklepie",
        "🛒",
        [
            {"emoji": "🏪🛒", "text": "Wchodzimy z rodzicem do sklepu i bierzemy koszyk."},
            {"emoji": "🍎🍞", "text": "Wkładamy do koszyka tylko te rzeczy, które są na naszej liście zakupów."},
            {"emoji": "🚶‍♂️🤍", "text": "Idę spokojnie obok rodzica. W sklepie jest dużo półek i ludzi."},
            {"emoji": "💶🛍️", "text": "Przy kasie czekamy w kolejce, płacimy za zakupy i pakujemy je do torby."},
            {"emoji": "🏠🍎", "text": "Wracamy do domu i rozpakowujemy zakupy."},
        ],
        {
            "prompt": "Co robimy z zakupami przy kasie?",
            "target": "Czekamy w kolejce i płacimy",
            "options": [
                {"label": "Czekamy w kolejce i płacimy", "emoji": "💶"},
                {"label": "Gramy w piłkę między półkami", "emoji": "⚽"},
                {"label": "Zdejmujemy buty", "emoji": "👟"},
            ],
        },
    ),
]
