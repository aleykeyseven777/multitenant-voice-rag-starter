"""Fictional demo menu (Forno Volt) for unit & voice matching tests."""

SAMPLE_MENU: list[dict] = [
    {
        "name": "Pizza Margherita",
        "category": "Pizza",
        "price": 8.50,
        "aliases": ["margherita", "margarita", "pizza margarita", "große pizza margherita"],
    },
    {"name": "Pizza Salami", "category": "Pizza", "price": 9.50, "aliases": ["salami pizza"]},
    {"name": "Pizza Prosciutto", "category": "Pizza", "price": 9.50, "aliases": ["pizza schinken"]},
    {"name": "Pizza Funghi", "category": "Pizza", "price": 9.00, "aliases": ["pilz pizza", "pizza champignon"]},
    {"name": "Pizza Tonno", "category": "Pizza", "price": 10.50, "aliases": ["thunfisch pizza", "pizza tunfisch"]},
    {"name": "Pizza Diavola", "category": "Pizza", "price": 10.00, "aliases": ["scharfe pizza"]},
    {"name": "Pizza Quattro Formaggi", "category": "Pizza", "price": 11.00, "aliases": ["quattro formaggi", "vier kaese"]},
    {"name": "Pasta Carbonara", "category": "Pasta", "price": 10.50, "aliases": ["carbonara"]},
    {"name": "Pasta Bolognese", "category": "Pasta", "price": 10.00, "aliases": ["bolognese"]},
    {"name": "Pasta Arrabiata", "category": "Pasta", "price": 9.00, "aliases": ["arrabiata", "arrabbiata"]},
    {"name": "Insalata Mista", "category": "Salate", "price": 6.50, "aliases": ["gemischter salat"]},
    {
        "name": "Insalata Caprese",
        "category": "Salate",
        "price": 8.50,
        "aliases": ["caprese", "mozzarella tomaten salat"],
    },
    {"name": "Tiramisu", "category": "Dessert", "price": 5.50, "aliases": ["tiramisu"]},
    {"name": "Panna Cotta", "category": "Dessert", "price": 5.00, "aliases": ["panna cotta"]},
    {
        "name": "Coca-Cola 0.33l",
        "category": "Getränke",
        "price": 2.80,
        "aliases": ["cola", "coca cola", "große cola", "grosse cola", "eine cola"],
    },
    {"name": "Coca-Cola Zero 0.33l", "category": "Getränke", "price": 2.80, "aliases": ["cola zero", "coca cola zero"]},
    {"name": "Fanta 0.33l", "category": "Getränke", "price": 2.80, "aliases": ["fanta", "fresta"]},
    {"name": "Sprite 0.33l", "category": "Getränke", "price": 2.80, "aliases": ["sprite", "sprit"]},
    {"name": "Mineralwasser 0.5l", "category": "Getränke", "price": 2.50, "aliases": ["wasser", "mineralwasser"]},
    {"name": "Pils 0.33l", "category": "Getränke", "price": 3.00, "aliases": ["pils", "bier"]},
]

PIZZAS = [i for i in SAMPLE_MENU if i["category"] == "Pizza"]
DRINKS = [i for i in SAMPLE_MENU if i["category"] == "Getränke"]
FOOD = [i for i in SAMPLE_MENU if i["category"] != "Getränke"]
