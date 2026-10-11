"""Language bookkeeping: which Wiktionary language names are stages of one language,
which languages descend from which, when each stage was spoken, and where to draw it.

Everything in this file is a modelling choice, written down so it can be argued with.

lineage(name)    Old English, Middle English and English are one lineage, "English".
                 Built from a manual map, then by stripping period prefixes
                 ("Old", "Middle", "Late", ...), then the name itself.
ANCESTORS        lineages a language descends from. A "derived from Latin" in a
                 Spanish entry is ambiguous (inherited or learned), so the walk in
                 build_events.py stops there instead of calling it a loan.
STAGES           conventional periodisations, years CE (negative is BCE). Only the
                 receiving stage dates a loan, so this is the time resolution of the
                 whole project: Middle English means 1150-1500, not a year.
LEARNED          classical languages that stayed in scholarly or religious use long
                 after they stopped being spoken. A loan from Late Latin can enter a
                 language in 1700; a loan from Old French cannot.
COORDS           rough homeland of each lineage, for drawing only.
"""
import csv
import functools
import os

END = 2023  # the snapshot year; "until now"

PREFIXES = ("Old ", "Middle ", "Early ", "Late ", "Medieval ", "Classical ", "New ",
            "Ancient ", "Renaissance ", "Contemporary ", "Modern ", "Biblical ",
            "Mishnaic ", "Imperial ")

MANUAL = {
    # English
    "Early Modern English": "English",
    # French: Anglo-Norman is the Old French of England
    "Anglo-Norman": "French", "Old Northern French": "French", "Anglo-French": "French",
    # Latin
    "Vulgar Latin": "Latin", "Ecclesiastical Latin": "Latin",
    # Greek
    "Koine Greek": "Greek", "Byzantine Greek": "Greek", "Mycenaean Greek": "Greek",
    "Attic Greek": "Greek", "Ionic Greek": "Greek", "Doric Greek": "Greek",
    "Epic Greek": "Greek", "Aeolic Greek": "Greek", "Hellenistic Greek": "Greek",
    "Medieval Greek": "Greek", "Katharevousa": "Greek", "Pontic Greek": "Greek",
    "Cappadocian Greek": "Greek", "Tsakonian": "Greek", "Griko": "Greek",
    # German and Low German
    "Old High German": "German", "Middle High German": "German",
    "Early New High German": "German",
    "Old Saxon": "Low German", "Middle Low German": "Low German",
    "German Low German": "Low German", "Dutch Low German": "Low German",
    # Norse
    "Old Norse": "Old Norse", "Old East Norse": "Old Norse", "Old West Norse": "Old Norse",
    "Old Icelandic": "Old Norse", "Old Norwegian": "Old Norse",
    "Norwegian Bokmål": "Norwegian", "Norwegian Nynorsk": "Norwegian",
    "Middle Norwegian": "Norwegian",
    # Frisian
    "West Frisian": "Frisian",
    # Romance odds and ends
    "Old Provençal": "Occitan", "Provençal": "Occitan",
    "Old Galician-Portuguese": "Portuguese",
    # Slavic
    "Old East Slavic": "Old East Slavic", "Old Novgorodian": "Old East Slavic",
    "Old Russian": "Old East Slavic", "Old Ruthenian": "Old Ruthenian",
    # Semitic, Egyptian
    "Modern Israeli Hebrew": "Hebrew", "Medieval Hebrew": "Hebrew",
    "Classical Syriac": "Aramaic", "Classical Mandaic": "Aramaic",
    "Jewish Babylonian Aramaic": "Aramaic", "Jewish Palestinian Aramaic": "Aramaic",
    "Christian Palestinian Aramaic": "Aramaic", "Samaritan Aramaic": "Aramaic",
    "Biblical Aramaic": "Aramaic", "Imperial Aramaic": "Aramaic", "Old Aramaic": "Aramaic",
    "Syriac": "Aramaic", "Demotic": "Egyptian",
    # Iranian, Turkic
    "Dari": "Persian", "Early New Persian": "Persian",
    "Ottoman Turkish": "Turkish", "Old Anatolian Turkish": "Turkish",
    # Indic
    "Vedic Sanskrit": "Sanskrit", "Apabhramsa": "Prakrit", "Gurjar Apabhramsa": "Prakrit",
    "Gandhari": "Prakrit",
    # Sinitic: one lineage
    "Literary Chinese": "Chinese", "Classical Chinese": "Chinese", "Mandarin": "Chinese",
    "Cantonese": "Chinese", "Hokkien": "Chinese", "Min Nan": "Chinese", "Teochew": "Chinese",
    "Hakka": "Chinese", "Wu": "Chinese", "Shanghainese": "Chinese", "Gan": "Chinese",
    "Xiang": "Chinese", "Jin": "Chinese", "Min Dong": "Chinese", "Min Bei": "Chinese",
    "Puxian Min": "Chinese", "Hainanese": "Chinese", "Taishanese": "Chinese",
    "Dungan": "Chinese", "Early Mandarin": "Chinese", "Leizhou Min": "Chinese",
    # names a prefix strip would get wrong
    "Ancient Macedonian": "Ancient Macedonian", "Ancient Ligurian": "Ancient Ligurian",
    "Old South Arabian": "Old South Arabian", "Ancient North Arabian": "Ancient North Arabian",
    "Old Turkic": "Old Turkic", "Old Prussian": "Old Prussian", "Old Uyghur": "Old Uyghur",
    "Middle Iranian": "Iranian", "Old Iranian": "Iranian",
}

# a few hundred rows name a language by its Wiktionary code, which the code list does not
# resolve: etymology-only stages and language families
CODES = {"okz": "Old Khmer", "xhm": "Middle Khmer", "zle-mru": "Middle Russian",
         "osn": "Old Sundanese", "pi": "Pali", "aa": "Afar", "tok": "Toki Pona"}
# a family is not a donor: "from a Turkic language" names no language
FAMILY_CODES = {"trk", "trk-ogr", "roa", "sla", "gmq", "gem", "cel", "cel-bry", "bnt", "xgn",
                "zhx", "ira", "azc", "sai-car", "sai-jiv", "qfa-hur", "mno"}

# not contact borrowing: constructed languages lend and borrow by design
CONSTRUCTED = {"Esperanto", "Ido", "Interlingua", "Volapük", "Novial", "Occidental",
               "Lojban", "Klingon", "Interlingue", "Lingua Franca Nova", "Quenya",
               "Sindarin", "Toki Pona", "Kotava", "Mundolinco", "Lingwa de Planeta",
               "Translingual"} | FAMILY_CODES

ROMANCE = {"French", "Spanish", "Portuguese", "Italian", "Romanian", "Catalan", "Occitan",
           "Galician", "Sicilian", "Venetian", "Aromanian", "Asturian", "Ladino",
           "Sardinian", "Neapolitan", "Romansch", "Friulian", "Walloon", "Norman", "Picard",
           "Franco-Provençal", "Aragonese", "Dalmatian", "Corsican", "Lombard",
           "Piedmontese", "Ligurian", "Emilian", "Ladin", "Mozarabic", "Leonese",
           "Extremaduran", "Mirandese", "Istriot", "Megleno-Romanian", "Istro-Romanian",
           "Jèrriais", "Guernsey Norman", "Gallo", "Romagnol", "Fala", "Judeo-Italian",
           "Gallurese", "Sassarese", "Champenois", "Lorrain", "Poitevin-Saintongeais"}
INDO_ARYAN = {"Hindi", "Urdu", "Bengali", "Marathi", "Gujarati", "Punjabi", "Nepali",
              "Sinhalese", "Odia", "Assamese", "Konkani", "Maithili", "Bhojpuri", "Sindhi",
              "Kashmiri", "Romani", "Dhivehi", "Awadhi", "Braj", "Rajasthani", "Magahi",
              "Chhattisgarhi", "Garhwali", "Kumaoni", "Dogri", "Saraiki", "Sylheti",
              "Chittagonian", "Phalura", "Shina", "Khowar", "Torwali", "Kalasha", "Pali",
              "Prakrit", "Bishnupriya Manipuri", "Hindustani", "Angika", "Marwari",
              "Oriya", "Vaghri", "Kachchi", "Rohingya", "Doteli", "Chakma", "Saurashtra",
              "Malvi", "Rajbanshi", "Southeast Pashayi", "Hajong", "Caribbean Hindustani",
              "Varli", "Deccani", "Mewari", "Kalami", "Luwati", "Lambadi", "Indus Kohistani",
              "Kholosi", "Bagheli", "Memoni", "Chinali", "Dhatki", "Sadri", "Halbi", "Bhili",
              "Fiji Hindi", "Domari", "Lomavren", "Haryanvi", "Bagri", "Hindko", "Pahari",
              "Kumaoni", "Nimadi", "Khandeshi", "Kamta", "Kurmali", "Bhadrawahi", "Gawar-Bati"}
NORTH_GERMANIC = {"Icelandic", "Faroese", "Norwegian", "Danish", "Swedish", "Norn",
                  "Elfdalian", "Gutnish", "Westrobothnian", "Scanian", "Jamtish"}

ANCESTORS = {}
for _l in ROMANCE:
    ANCESTORS[_l] = {"Latin"}
for _l in INDO_ARYAN:
    ANCESTORS[_l] = {"Sanskrit", "Prakrit", "Pali"} - {_l}
for _l in NORTH_GERMANIC:
    ANCESTORS[_l] = {"Old Norse"}
ANCESTORS.update({
    "Galician": {"Latin", "Portuguese"},
    "Scots": {"English"}, "Yola": {"English"}, "Fingallian": {"English"},
    "Yiddish": {"German"}, "Luxembourgish": {"German"}, "Alemannic German": {"German"},
    "Bavarian": {"German"}, "Pennsylvania German": {"German"}, "Cimbrian": {"German"},
    "Mòcheno": {"German"}, "Hunsrik": {"German"}, "East Central German": {"German"},
    "Swiss German": {"German"}, "Silesian German": {"German"},
    "Plautdietsch": {"Low German"},
    "Dutch": {"Frankish"}, "Afrikaans": {"Dutch"}, "West Flemish": {"Dutch"},
    "Zealandic": {"Dutch"}, "Limburgish": {"Dutch"}, "Jersey Dutch": {"Dutch"},
    "Saterland Frisian": {"Frisian"}, "North Frisian": {"Frisian"},
    "Russian": {"Old East Slavic"},
    "Ukrainian": {"Old East Slavic", "Old Ruthenian"},
    "Belarusian": {"Old East Slavic", "Old Ruthenian"},
    "Rusyn": {"Old East Slavic", "Old Ruthenian"},
    "Old Ruthenian": {"Old East Slavic"},
    "Bulgarian": {"Church Slavonic"}, "Macedonian": {"Church Slavonic"},
    "Scottish Gaelic": {"Irish"}, "Manx": {"Irish"},
    "Maltese": {"Arabic"}, "Coptic": {"Egyptian"},
    "Assyrian Neo-Aramaic": {"Aramaic"}, "Turoyo": {"Aramaic"},
    "Tajik": {"Persian"}, "Hazaragi": {"Persian"},
    "Indonesian": {"Malay"}, "Urak Lawoi'": {"Malay"}, "Nheengatu": {"Tupi"},
    "Malayalam": {"Tamil"},
    "Dzongkha": {"Tibetan"}, "Ladakhi": {"Tibetan"}, "Balti": {"Tibetan"},
    "Uyghur": {"Old Uyghur", "Chagatai"}, "Uzbek": {"Chagatai"},
    "Tigrinya": {"Ge'ez"}, "Tigre": {"Ge'ez"},
    "Prakrit": {"Sanskrit"}, "Pali": {"Sanskrit"},
    # creoles: the lexifier is closer to a parent than to a donor
    "Haitian Creole": {"French"}, "Louisiana Creole": {"French"},
    "Mauritian Creole": {"French"}, "Seychellois Creole": {"French"},
    "Antillean Creole": {"French"}, "Guianese Creole": {"French"},
    "Tok Pisin": {"English"}, "Bislama": {"English"}, "Jamaican Creole": {"English"},
    "Krio": {"English"}, "Nigerian Pidgin": {"English"}, "Sranan Tongo": {"English"},
    "Pijin": {"English"}, "Papiamentu": {"Spanish", "Portuguese"},
    "Chavacano": {"Spanish"}, "Kabuverdianu": {"Portuguese"},
})

# (start, end) in years CE. A name not listed here cannot date a loan as a receiver.
STAGES = {
    "Old English": (450, 1150), "Middle English": (1150, 1500),
    "Early Modern English": (1500, 1700), "English": (1500, END),
    "Scots": (1450, END), "Early Scots": (1100, 1450), "Middle Scots": (1450, 1700),
    "Old French": (842, 1400), "Anglo-Norman": (1066, 1400),
    "Old Northern French": (900, 1400), "Middle French": (1400, 1600), "French": (1600, END),
    "Norman": (1400, END),
    "Old Latin": (-700, -75), "Classical Latin": (-75, 200), "Vulgar Latin": (-200, 700),
    "Late Latin": (200, 700), "Ecclesiastical Latin": (200, END),
    "Medieval Latin": (700, 1500), "Renaissance Latin": (1300, 1650),
    "New Latin": (1500, END), "Contemporary Latin": (1900, END), "Latin": (-700, END),
    "Mycenaean Greek": (-1600, -1100), "Ancient Greek": (-800, 300),
    "Koine Greek": (-300, 600), "Byzantine Greek": (600, 1453), "Greek": (1453, END),
    "Old High German": (750, 1050), "Middle High German": (1050, 1350),
    "Early New High German": (1350, 1650), "German": (1650, END),
    "Old Saxon": (800, 1150), "Middle Low German": (1150, 1600), "Low German": (1600, END),
    "Old Dutch": (500, 1150), "Middle Dutch": (1150, 1500), "Dutch": (1500, END),
    "Afrikaans": (1700, END), "Frankish": (200, 900), "Gothic": (300, 600),
    "Old Frisian": (800, 1550), "West Frisian": (1550, END),
    "Old Norse": (700, 1350), "Old East Norse": (700, 1100), "Old West Norse": (700, 1350),
    "Old Swedish": (1225, 1526), "Swedish": (1526, END),
    "Old Danish": (1100, 1500), "Danish": (1500, END),
    "Middle Norwegian": (1350, 1525), "Norwegian": (1525, END),
    "Norwegian Bokmål": (1525, END), "Norwegian Nynorsk": (1525, END),
    "Icelandic": (1550, END), "Faroese": (1400, END),
    "Old Spanish": (900, 1500), "Spanish": (1500, END),
    "Old Portuguese": (1100, 1500), "Old Galician-Portuguese": (1100, 1500),
    "Portuguese": (1500, END), "Galician": (1500, END),
    "Old Italian": (960, 1500), "Italian": (1500, END),
    "Old Catalan": (1100, 1500), "Catalan": (1500, END),
    "Old Occitan": (1000, 1500), "Occitan": (1500, END),
    "Romanian": (1521, END),
    "Old Irish": (600, 900), "Middle Irish": (900, 1200), "Irish": (1200, END),
    "Scottish Gaelic": (1200, END),
    "Old Welsh": (800, 1100), "Middle Welsh": (1100, 1500), "Welsh": (1500, END),
    "Old Breton": (800, 1100), "Middle Breton": (1100, 1650), "Breton": (1650, END),
    "Old Cornish": (800, 1200), "Middle Cornish": (1200, 1575), "Cornish": (1575, END),
    "Old East Slavic": (1000, 1400), "Old Novgorodian": (1000, 1400),
    "Russian": (1400, END), "Old Ruthenian": (1300, 1700), "Old Ukrainian": (1300, 1700),
    "Old Belarusian": (1300, 1700), "Ukrainian": (1700, END), "Belarusian": (1700, END),
    "Old Church Slavonic": (860, 1100), "Church Slavonic": (1100, END),
    "Old Polish": (1136, 1500), "Middle Polish": (1500, 1750), "Polish": (1500, END),
    "Old Czech": (1200, 1500), "Czech": (1500, END),
    "Middle Bulgarian": (1100, 1400), "Bulgarian": (1400, END),
    "Old Hungarian": (896, 1526), "Hungarian": (1526, END),
    "Finnish": (1540, END), "Estonian": (1500, END),
    "Old Lithuanian": (1500, 1700), "Lithuanian": (1547, END),
    "Old Armenian": (400, 1100), "Middle Armenian": (1100, 1700), "Armenian": (1700, END),
    "Old Georgian": (400, 1100), "Middle Georgian": (1100, 1800), "Georgian": (1800, END),
    "Old Persian": (-600, -300), "Middle Persian": (-300, 900),
    "Classical Persian": (800, 1500), "Persian": (800, END), "Parthian": (-250, 400),
    "Old Anatolian Turkish": (1100, 1300), "Ottoman Turkish": (1300, 1928),
    "Turkish": (1928, END), "Old Turkic": (700, 1300), "Chagatai": (1300, 1921),
    "Arabic": (400, END), "Classical Arabic": (400, END), "Andalusian Arabic": (711, 1610),
    "Hebrew": (-1000, END), "Biblical Hebrew": (-1000, -200), "Mishnaic Hebrew": (0, 500),
    "Medieval Hebrew": (500, 1800), "Modern Israeli Hebrew": (1880, END),
    "Aramaic": (-900, END), "Imperial Aramaic": (-700, -200), "Classical Syriac": (100, 1300),
    "Egyptian": (-3000, 400), "Late Egyptian": (-1350, -700), "Coptic": (200, 1700),
    "Akkadian": (-2500, 100), "Sumerian": (-3100, -1700),
    "Sanskrit": (-1500, END), "Vedic Sanskrit": (-1500, -500),
    "Classical Sanskrit": (-500, 1000), "Pali": (-300, END), "Prakrit": (-300, 1000),
    "Old Hindi": (1000, 1500), "Hindi": (1500, END), "Urdu": (1500, END),
    "Old Bengali": (950, 1350), "Middle Bengali": (1350, 1800), "Bengali": (1800, END),
    "Early Assamese": (1200, 1500), "Middle Assamese": (1500, 1800), "Assamese": (1800, END),
    "Old Gujarati": (1200, 1500), "Middle Gujarati": (1500, 1800), "Gujarati": (1800, END),
    "Old Marathi": (1000, 1350), "Marathi": (1350, END),
    "Old Punjabi": (1100, 1600), "Punjabi": (1600, END),
    "Old Kannada": (450, 1200), "Middle Kannada": (1200, 1700), "Kannada": (1700, END),
    "Old Tamil": (-300, 700), "Middle Tamil": (700, 1600), "Tamil": (1600, END),
    "Old Chinese": (-1250, 200), "Middle Chinese": (400, 1200),
    "Literary Chinese": (-500, 1920), "Chinese": (-1250, END),
    "Old Japanese": (700, 800), "Middle Japanese": (800, 1600),
    "Early Middle Japanese": (800, 1200), "Late Middle Japanese": (1200, 1600),
    "Early Modern Japanese": (1600, 1868), "Japanese": (1600, END),
    "Old Korean": (0, 900), "Late Old Korean": (700, 900), "Middle Korean": (900, 1600),
    "Early Modern Korean": (1600, 1900), "Korean": (1600, END),
    "Middle Vietnamese": (1500, 1800), "Vietnamese": (1800, END),
    "Old Khmer": (600, 1400), "Middle Khmer": (1400, 1800), "Khmer": (1800, END),
    "Old Mon": (500, 1100), "Middle Mon": (1100, 1500), "Mon": (1500, END),
    "Old Burmese": (1100, 1500), "Burmese": (1500, END),
    "Old Javanese": (800, 1500), "Javanese": (1500, END),
    "Old Malay": (600, 1400), "Classical Malay": (1400, 1900), "Malay": (1400, END),
    "Classical Mongolian": (1200, 1900), "Middle Mongolian": (1200, 1600),
    "Mongolian": (1600, END), "Classical Tibetan": (650, 1900), "Tibetan": (650, END),
    "Classical Nahuatl": (1300, 1800), "Old Tupi": (1500, 1800),
}

LEARNED = {"Latin", "Old Latin", "Classical Latin", "Late Latin", "Ecclesiastical Latin",
           "Medieval Latin", "Renaissance Latin", "New Latin", "Contemporary Latin",
           "Ancient Greek", "Koine Greek", "Sanskrit", "Vedic Sanskrit", "Classical Sanskrit",
           "Pali", "Literary Chinese", "Old Church Slavonic", "Church Slavonic",
           "Biblical Hebrew", "Classical Syriac", "Ge'ez", "Old Armenian", "Sumerian",
           "Classical Tibetan", "Avestan"}

# rough homelands (lat, lon), for drawing only
COORDS = {
    "English": (52.5, -1.5), "Scots": (55.9, -3.2), "French": (47.5, 2.0),
    "Latin": (41.9, 12.5), "Greek": (38.0, 23.7), "German": (50.5, 10.5),
    "Low German": (53.3, 9.0), "Dutch": (52.2, 5.3), "Frisian": (53.2, 6.0),
    "Frankish": (50.0, 6.5), "Gothic": (46.0, 30.0), "Old Norse": (61.0, 10.0),
    "Swedish": (59.5, 16.5), "Danish": (55.8, 10.5), "Norwegian": (61.5, 8.0),
    "Icelandic": (64.9, -18.6), "Faroese": (62.0, -6.8), "Spanish": (40.4, -3.7),
    "Portuguese": (39.6, -8.0), "Galician": (42.8, -8.0), "Italian": (43.8, 11.2),
    "Catalan": (41.6, 1.5), "Occitan": (43.8, 2.5), "Romanian": (45.9, 24.9),
    "Sicilian": (37.5, 14.0), "Venetian": (45.6, 12.2), "Norman": (49.2, -0.4),
    "Irish": (53.2, -8.0), "Scottish Gaelic": (57.3, -5.0), "Welsh": (52.4, -3.8),
    "Breton": (48.2, -3.0), "Cornish": (50.3, -5.0), "Russian": (55.7, 37.6),
    "Old East Slavic": (50.4, 30.5), "Old Ruthenian": (52.5, 27.0),
    "Ukrainian": (49.0, 31.5), "Belarusian": (53.7, 27.9), "Polish": (52.0, 19.0),
    "Czech": (49.8, 15.5), "Slovak": (48.7, 19.7), "Serbo-Croatian": (44.5, 17.8),
    "Slovene": (46.1, 14.8), "Bulgarian": (42.7, 25.5), "Macedonian": (41.6, 21.7),
    "Church Slavonic": (41.1, 23.5), "Hungarian": (47.2, 19.5), "Finnish": (62.0, 25.7),
    "Estonian": (58.6, 25.0), "Lithuanian": (55.2, 23.9), "Latvian": (56.9, 24.6),
    "Albanian": (41.2, 20.0), "Basque": (43.0, -2.5), "Maltese": (35.9, 14.4),
    "Yiddish": (52.2, 21.0), "Romani": (46.5, 21.0), "Armenian": (40.0, 44.5),
    "Georgian": (42.0, 43.5), "Persian": (32.5, 53.0), "Arabic": (25.0, 41.0),
    "Turkish": (40.5, 31.0), "Azerbaijani": (40.4, 47.5), "Kazakh": (48.0, 67.0),
    "Uzbek": (41.3, 64.5), "Uyghur": (41.0, 84.0), "Tatar": (55.8, 49.1),
    "Mongolian": (47.0, 104.0), "Chagatai": (39.6, 66.9), "Old Turkic": (47.5, 102.0),
    "Hebrew": (31.8, 35.2), "Aramaic": (35.0, 39.0), "Akkadian": (32.5, 44.4),
    "Sumerian": (31.0, 46.0), "Egyptian": (26.0, 32.0), "Coptic": (27.5, 30.8),
    "Ge'ez": (14.1, 38.7), "Amharic": (9.0, 38.7), "Swahili": (-6.0, 39.0),
    "Hausa": (12.0, 8.5), "Yoruba": (7.5, 4.0), "Zulu": (-28.5, 31.0),
    "Afrikaans": (-30.5, 22.5), "Sanskrit": (26.0, 80.5), "Pali": (24.8, 85.0),
    "Prakrit": (23.5, 77.5), "Hindi": (27.0, 79.0), "Urdu": (31.0, 72.5),
    "Bengali": (23.7, 90.0), "Punjabi": (31.0, 75.5), "Gujarati": (22.5, 71.5),
    "Marathi": (19.0, 75.0), "Tamil": (11.0, 78.5), "Telugu": (16.5, 79.5),
    "Kannada": (14.5, 76.0), "Malayalam": (10.0, 76.5), "Sinhalese": (7.5, 80.7),
    "Nepali": (28.0, 84.0), "Assamese": (26.2, 92.5), "Tibetan": (30.0, 91.0),
    "Burmese": (21.0, 96.0), "Thai": (15.0, 101.0), "Khmer": (12.5, 104.5),
    "Lao": (19.0, 102.5), "Vietnamese": (21.0, 105.8), "Mon": (16.5, 97.6),
    "Malay": (3.0, 101.5), "Indonesian": (-6.2, 106.8), "Javanese": (-7.5, 110.5),
    "Tagalog": (14.6, 121.0), "Cebuano": (10.3, 123.9), "Chinese": (34.5, 112.0),
    "Japanese": (35.0, 136.0), "Korean": (37.0, 127.5), "Manchu": (43.0, 125.0),
    "Hawaiian": (20.8, -156.3), "Maori": (-38.0, 176.0), "Nahuatl": (19.4, -99.1),
    "Quechua": (-13.5, -72.0), "Tupi": (-23.0, -46.0), "Sranan Tongo": (5.8, -55.2),
    "Malagasy": (-19.0, 47.0), "Tajik": (38.6, 68.8), "Pashto": (34.0, 69.0),
    "Northern Kurdish": (37.5, 42.0), "Kyrgyz": (41.5, 74.5), "Bashkir": (54.5, 56.0),
    "Crimean Tatar": (45.0, 34.0), "Ladino": (41.0, 28.9), "Old Prussian": (54.7, 20.5),
    "Middle Persian": (32.5, 53.0), "Manx": (54.2, -4.5), "Luxembourgish": (49.6, 6.1),
}


def _known_names():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "wiktionary_codes.csv")
    if not os.path.exists(path):
        return set()
    with open(path, encoding="utf-8") as f:
        return {row[1] for row in csv.reader(f) if len(row) > 1}


KNOWN = _known_names() | set(MANUAL) | set(MANUAL.values()) | set(STAGES)


@functools.lru_cache(maxsize=None)
def lineage(name):
    if name is None:
        return None
    if name in MANUAL:
        return MANUAL[name]
    for suffix, lin in ((" Arabic", "Arabic"), (" Nahuatl", "Nahuatl"), (" Prakrit", "Prakrit"),
                        (" Malay", "Malay")):
        if name.endswith(suffix):
            return lin
    # strip period prefixes one at a time ("Late Old Korean" -> "Old Korean" -> "Korean"),
    # keeping the shortest form that is a real language name, so that
    # "New Zealand English" does not become "Zealand English"
    best, base = name, name
    while True:
        p = next((p for p in PREFIXES if base.startswith(p) and len(base) > len(p)), None)
        if p is None:
            break
        base = base[len(p):]
        if base in KNOWN:
            best = base
    return MANUAL.get(best, best)


def normalize(name):
    """The language name as the rest of the code expects it: no stray spaces, codes
    resolved, a reconstructed language given by code ("sai-car-pro") marked as proto."""
    if name is None:
        return None
    name = name.strip()
    if name.endswith("-pro"):
        return "Proto-" + name
    return CODES.get(name, name)


def is_proto(name):
    return name is not None and (name.startswith("Proto-") or name.startswith("Pre-"))


def excluded(name):
    return name is None or name in CONSTRUCTED or is_proto(name)


def ancestors(lin):
    return ANCESTORS.get(lin, set())


def interval(name):
    return STAGES.get(name)


def learned(name):
    return name in LEARNED


_SPAN = {}
_STAGES_BY_LIN = {}
for _n, (_a, _b) in STAGES.items():
    _l = lineage(_n)
    lo, hi = _SPAN.get(_l, (_a, _b))
    _SPAN[_l] = (min(lo, _a), max(hi, _b))
    _STAGES_BY_LIN.setdefault(_l, []).append((_a, _b))


def lineage_span(lin):
    return _SPAN.get(lin)


SHORT = 150   # years; see window()


def window(recv, donor):
    """When could this loan have entered the receiving language? None if undatable.

    The window is the overlap of the receiving stage and the donor stage. A learned
    donor only bounds it from below. A historical stage (Middle English) dates the
    loan this way without further argument: the word is attested in that stage.

    The modern stage needs one exception. "Swedish, from Middle Low German" says the
    word is in Swedish today, not that it arrived in the 74 years between 1526 and the
    end of Middle Low German; Wiktionary often skips the Old Swedish form. So when the
    receiver is the present-day stage and its overlap with the donor is shorter than
    SHORT years, or empty (an English page saying "from Old French"), the window opens
    back to the start of the latest earlier stage that coexisted with the donor: Old
    Swedish, Middle English. Not further: Old French and Old English overlap from 842
    to 1150, but a French loan into English before the Conquest is rare, and an
    uninformed spread over the whole overlap would put half of them there.

    A long overlap is kept as it is: English Wiktionary writes a loan that came through
    Middle English as "From Middle English ...", so a bare "borrowed from Ottoman
    Turkish" on an English page is post-1500.
    """
    r = interval(recv)
    if r is None:
        return None
    d = interval(donor)
    if d is None:
        return r
    d_hi = END if learned(donor) else d[1]
    lo, hi = max(r[0], d[0]), min(r[1], d_hi)
    if lo < hi and (hi - lo >= SHORT or r[1] < END):
        return lo, hi
    earlier = [a for a, b in _STAGES_BY_LIN.get(lineage(recv), [])
               if b < END and min(b, d_hi) > max(a, d[0])]
    if not earlier:
        return (lo, hi) if lo < hi else None
    lo = max(max(earlier), d[0])
    hi = min(lineage_span(lineage(recv))[1], d_hi)
    return (lo, hi) if lo < hi else None
