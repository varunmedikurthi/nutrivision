"""Build app/data/nutrition.csv. Every row records where its numbers came from.

U = USDA FNDDS 2021-2023 (public domain)      I = Indian Nutrient Databank (INDB)
X = INDB with frying oil corrected            R = calculated here from ingredient weights

INDB counts ALL oil poured in the pan as eaten, so its deep-fried dishes read 550-800 kcal/100 g.
For X rows the pan oil is removed and 12 % oil uptake (by weight of the food) is added back.
"""
import csv, os, sys, re
sys.path.insert(0, os.environ.get("REF_DIR", os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.environ.get("REF_DIR", os.path.dirname(os.path.abspath(__file__))))
from nut_look import F, I
sys.path.insert(0, HERE)
from classes import CLASSES, NOT_FOOD

# form -> (areal density g/cm2 seen from above, category)
FORM = dict(rice=1.7, curry=3.0, soup=4.0, drink=6.5, flatbread=.18, thickbread=.35, dosa=.22, snack=1.5, sweet=1.8,
            cake=2.3, sandwich=2.6, noodles=1.9, salad=.9, meat=2.2, dip=1.6, pizza=.75, fruit=3.2, pieces=1.2, cup=3.5)
ING = {  # per 100 g: kcal, protein, carbs, fat, fibre (USDA SR reference values)
 "maida": (364, 10.3, 76.3, 1.0, 2.7), "sugar": (387, 0, 100, 0, 0), "oil": (884, 0, 0, 100, 0), "ghee": (876, .3, 0, 99, 0),
 "besan": (387, 22.4, 57.8, 6.7, 10.8), "rice flour": (366, 5.9, 80.1, 1.4, 2.4), "coconut": (354, 3.3, 15.2, 33.5, 9),
 "jaggery": (383, .4, 98, .1, 0), "milk": (61, 3.2, 4.8, 3.3, 0), "curd": (61, 3.5, 4.7, 3.3, 0), "water": (0, 0, 0, 0, 0),
 "cream": (340, 2.8, 2.7, 36, 0), "gelatine": (335, 85.6, 0, .1, 0), "bun": (267, 9.4, 49.2, 3.6, 2.3),
 "sago": (358, .2, 88.7, 0, .9)}
def u(n): i, q, p = F[n]; return tuple(q[k] for k in ("kcal", "p", "c", "f", "fb"))
def ind(c): q = I[c][1]; return tuple(float(q[k] or 0) for k in ("kcal", "p", "c", "f", "fb"))
def unfry(c, own_fat, uptake=.12):
    k, p, cb, f, fb = ind(c); x = f - own_fat; m = (100 - x) * (1 + uptake); g = lambda v: v / m * 100
    p, cb, fb, f = g(p), g(cb), g(fb), g(own_fat + uptake * (100 - x))
    return 4 * p + 4 * cb + 9 * f, p, cb, f, fb
def recipe(parts, cooked=None):
    t = [0] * 5; w = 0
    for n, g in parts.items():
        v = n if isinstance(n, tuple) else ING.get(n) or u(n)
        t = [a + b * g / 100 for a, b in zip(t, v)]; w += g
    return tuple(a / (cooked or w) * 100 for a in t)

# key: (display name, group, diet, kind, reference, serving label, grams, form)
V, E, N = "veg", "egg", "non-veg"
T = {}
def add(key, name, group, diet, kind, ref, serve, g, form, note=""): T[key] = (name, group, diet, kind, ref, serve, g, form, note)
for l in """
aloo_gobi|Aloo gobi|Indian mains|veg|I|ASC171|1 bowl|175|curry
aloo_masala|Aloo masala (dry potato)|Indian mains|veg|I|ASC178|1 bowl|105|curry
apple|Apple|Fruit & veg|veg|U|Apple, raw|1 medium|200|fruit
apple_pie|Apple pie|Desserts|egg|U|Pie, apple|1 slice|155|cake
baby_back_ribs|Baby back ribs|Meat & seafood|non-veg|U|Pork, ribs|4 ribs|140|meat
baklava|Baklava|Desserts|veg|U|Baklava|1 piece|80|sweet
banana|Banana|Fruit & veg|veg|U|Banana, raw|1 medium|126|fruit
beef_carpaccio|Beef carpaccio|Meat & seafood|non-veg|U|Steak tartare|1 plate|110|pieces
beef_tartare|Beef tartare|Meat & seafood|non-veg|U|Steak tartare|1 portion|140|meat
beet_salad|Beet salad|Salads|veg|U|Beets, fresh, cooked, fat added|1 bowl|175|salad
beignets|Beignets|Desserts|egg|U|Beignet|2 pieces|90|snack
bhel_sev_puri|Bhel / sev puri|Indian snacks|veg|X|OSR114:2|1 plate|150|snack
bhindi_masala|Bhindi masala|Indian mains|veg|I|ASC184|1 bowl|150|curry
bibimbap|Bibimbap|Rice dishes|non-veg|U|Bibimbap, Korean|1 bowl|400|rice
bread_pudding|Bread pudding|Desserts|egg|U|Pudding, bread|1 bowl|150|cake
breakfast_burrito|Breakfast burrito|Sandwiches & wraps|egg|U|Burrito, NFS|1 regular|220|sandwich
bruschetta|Bruschetta|Snacks|veg|U|Bruschetta|3 slices|130|snack
butter_chicken|Butter chicken / tikka masala|Indian mains|non-veg|I|ASC242|1 bowl|220|curry
butter_naan|Butter naan|Indian breads|veg|U|Bread, naan|1 naan|90|thickbread
caesar_salad|Caesar salad|Salads|non-veg|U|Caesar salad, with romaine, no dressing|1 bowl|160|salad
cannoli|Cannoli|Desserts|egg|U|Pastry, Italian, with cheese|1 piece|85|sweet
caprese_salad|Caprese salad|Salads|veg|R|caprese|1 plate|180|salad
carrot_cake|Carrot cake|Desserts|egg|U|Cake or cupcake, carrot|1 slice|120|cake
ceviche|Ceviche|Meat & seafood|non-veg|U|Ceviche|1 cup|250|curry
chana_masala|Chana masala (chole)|Indian mains|veg|I|ASC162|1 bowl|200|curry
chapati|Chapati / roti|Indian breads|veg|U|Bread, chappatti or roti|1 medium|40|flatbread
cheese_plate|Cheese plate|Snacks|veg|U|Cheese, NFS|1 portion|85|pieces
cheesecake|Cheesecake|Desserts|egg|U|Cheesecake, plain|1 slice|125|cake
chicken_curry|Chicken curry|Indian mains|non-veg|I|ASC240|1 bowl|240|curry
chicken_quesadilla|Chicken quesadilla|Sandwiches & wraps|non-veg|U|Quesadilla, chicken|1 full|140|thickbread
chicken_tikka|Chicken tikka|Indian mains|non-veg|I|ASC241|6 pieces|150|meat
chicken_wings|Chicken wings|Meat & seafood|non-veg|U|Chicken wing, fried, coated, from raw|5 wings|200|meat
chocolate_cake|Chocolate cake|Desserts|egg|U|Cake or cupcake, chocolate with chocolate icing, bakery|1 slice|110|cake
chocolate_mousse|Chocolate mousse|Desserts|egg|U|Mousse|1 cup|120|cup
churros|Churros|Desserts|egg|U|Churros|3 pieces|90|snack
clam_chowder|Clam chowder|Soups|non-veg|U|Soup, bisque|1 bowl|250|soup
club_sandwich|Club sandwich|Sandwiches & wraps|non-veg|U|Club sandwich or sub, restaurant|1 sandwich|180|sandwich
coconut_chutney|Coconut chutney|Sauces & sides|veg|I|ASC386|2 tablespoons|40|dip
corn|Corn|Fruit & veg|veg|U|Corn, cooked, from restaurant|1 ear|108|fruit
crab_cakes|Crab cakes|Meat & seafood|non-veg|U|Shrimp, cake or patty|2 cakes|170|meat
creme_brulee|Creme brulee|Desserts|egg|R|creme|1 ramekin|120|cup
cucumber|Cucumber|Fruit & veg|veg|U|Cucumber, raw|1 cup, sliced|120|salad
cup_cakes|Cupcake|Desserts|egg|U|Cake or cupcake, white with chocolate icing, bakery|1 cupcake|90|sweet
dahi_vada|Dahi vada|Indian snacks|veg|X|ASC279:3|2 pieces|180|curry
dal_makhani|Dal makhani|Indian mains|veg|I|ASC160|1 bowl|200|curry
dal_tadka|Dal tadka / toor dal|Indian mains|veg|I|OSR142|1 bowl|200|curry
deviled_eggs|Deviled eggs|Snacks|egg|U|Egg, deviled|3 halves|90|pieces
dhokla|Dhokla|Indian snacks|veg|I|BFP440|4 pieces|160|snack
donuts|Donut|Desserts|egg|U|Doughnut, NFS|1 donut|75|sweet
dum_aloo|Dum aloo|Indian mains|veg|X|ASC214:2|1 bowl|200|curry
edamame|Edamame|Snacks|veg|U|Edamame, cooked|1 cup|160|pieces
egg_curry|Egg curry|Indian mains|egg|I|BFP240|1 bowl|200|curry
eggs_benedict|Eggs benedict|Breakfast|egg|U|Egg, Benedict|1 piece|155|sandwich
escargots|Escargots|Meat & seafood|non-veg|U|Escargot|6 snails|30|pieces
falafel|Falafel|Snacks|veg|U|Falafel|5 pieces|85|snack
filet_mignon|Filet mignon|Meat & seafood|non-veg|U|Beef, steak, tenderloin|1 steak|160|meat
fish_curry|Fish curry|Indian mains|non-veg|I|ASC246|1 bowl|240|curry
fish_fry|Fish fry|Meat & seafood|non-veg|U|Fish, NS as to type, fried|1 piece|135|meat
foie_gras|Foie gras|Meat & seafood|non-veg|U|Liver, paste or pate|1 portion|60|meat
french_fries|French fries|Snacks|veg|U|Potato, french fries, NFS|1 medium serving|115|pieces
french_onion_soup|French onion soup|Soups|veg|U|Soup, French onion|1 bowl|245|soup
french_toast|French toast|Breakfast|egg|U|French toast, plain|2 slices|130|thickbread
fried_calamari|Fried calamari|Meat & seafood|non-veg|U|Calamari, fried|1 cup|135|pieces
fried_rice|Fried rice|Rice dishes|veg|U|Rice, fried, NFS|1 plate|250|rice
frozen_yogurt|Frozen yogurt|Desserts|veg|U|Frozen yogurt, NFS|1 cup|160|cup
garlic_bread|Garlic bread|Snacks|veg|U|Garlic bread, NFS|2 slices|80|thickbread
gnocchi|Gnocchi|Pasta & noodles|egg|U|Gnocchi, potato|1 plate|190|noodles
greek_salad|Greek salad|Salads|veg|U|Greek Salad, no dressing|1 bowl|200|salad
green_chutney|Green chutney|Sauces & sides|veg|I|OSR098|2 tablespoons|35|dip
grilled_cheese_sandwich|Grilled cheese sandwich|Sandwiches & wraps|veg|U|Grilled cheese sandwich, NFS|1 sandwich|116|sandwich
guacamole|Guacamole|Sauces & sides|veg|U|Guacamole, NFS|4 tablespoons|60|dip
gulab_jamun|Gulab jamun|Indian sweets|veg|X|ASC348:5|2 pieces|100|sweet
hamburger|Burger|Sandwiches & wraps|non-veg|U|Hamburger, NFS|1 burger|145|sandwich
hot_and_sour_soup|Hot and sour soup|Soups|non-veg|U|Soup, hot and sour|1 bowl|245|soup
hot_dog|Hot dog|Sandwiches & wraps|non-veg|U|Hot dog sandwich, NFS, on white bun|1 hot dog|102|sandwich
huevos_rancheros|Huevos rancheros|Breakfast|egg|U|Huevos rancheros|1 plate|236|curry
hummus|Hummus|Sauces & sides|veg|U|Hummus, plain|4 tablespoons|60|dip
ice_cream|Ice cream|Desserts|veg|U|Ice cream, NFS|1 scoop|120|cup
idli|Idli|Indian breakfast|veg|U|Idli|2 pieces|76|snack
kachori|Kachori|Indian snacks|veg|X|BFP118:3|2 pieces|100|snack
kadai_paneer|Kadai paneer|Indian mains|veg|I|ASC195|1 bowl|200|curry
kathi_roll|Kathi roll|Sandwiches & wraps|veg|I|ASC149|1 roll|180|sandwich
kebab|Kebab|Indian mains|non-veg|I|BFP199|3 kebabs|135|meat
kheer|Kheer|Indian sweets|veg|U|Firni, Indian pudding|1 bowl|150|curry
khichdi|Khichdi|Rice dishes|veg|I|BFP576|1 bowl|250|curry
laddu|Laddu|Indian sweets|veg|I|ASC343|2 pieces|70|sweet
lasagna|Lasagna|Pasta & noodles|non-veg|U|Lasagna with meat, from restaurant|1 piece|230|cake
lobster_bisque|Lobster bisque|Soups|non-veg|U|Soup, bisque|1 bowl|255|soup
macaroni_and_cheese|Macaroni and cheese|Pasta & noodles|veg|U|Macaroni or noodles with cheese|1 cup|230|noodles
macarons|Macarons|Desserts|egg|U|Cookie, macaroon|3 pieces|60|sweet
mango|Mango|Fruit & veg|veg|U|Mango, raw|1 cup, sliced|165|fruit
grapes|Grapes|Fruit & veg|veg|U|Grapes, raw|1 cup|150|pieces
masala_dosa|Masala dosa|Indian breakfast|veg|I|ASC146|1 dosa|210|dosa
medu_vada|Medu vada|Indian breakfast|veg|U|Vada|2 pieces|100|snack
miso_soup|Miso soup|Soups|veg|U|Soup, miso or tofu|1 bowl|245|soup
mussels|Mussels|Meat & seafood|non-veg|U|Mussels|12 mussels|180|pieces
mutton_curry|Mutton curry|Indian mains|non-veg|I|ASC227|1 bowl|240|curry
nachos|Nachos|Snacks|veg|U|Nachos, NFS|1 plate|250|pieces
omelette|Omelette|Breakfast|egg|U|Egg omelet or scrambled egg, NS as to fat type|2-egg omelette|110|thickbread
onion_rings|Onion rings|Snacks|veg|U|Fried onion rings|1 serving|120|pieces
orange|Orange|Fruit & veg|veg|U|Orange, raw|1 medium|154|fruit
oysters|Oysters|Meat & seafood|non-veg|U|Oysters, raw|6 oysters|90|pieces
pad_thai|Pad thai|Pasta & noodles|non-veg|U|Pad Thai, NFS|1 plate|300|noodles
paella|Paella|Rice dishes|non-veg|U|Paella, NFS|1 plate|300|rice
pakode|Pakora / pakode|Indian snacks|veg|U|Pakora|6 pieces|72|snack
palak_paneer|Palak paneer|Indian mains|veg|U|Palak Paneer|1 bowl|200|curry
pancakes|Pancakes|Breakfast|egg|U|Pancakes, NFS|3 medium|150|cake
paneer_butter_masala|Paneer butter masala / shahi paneer|Indian mains|veg|I|ASC221|1 bowl|200|curry
panna_cotta|Panna cotta|Desserts|non-veg|R|panna|1 portion|120|cup
paratha|Paratha|Indian breads|veg|U|Bread, paratha|1 paratha|70|thickbread
pav_bhaji|Pav bhaji|Indian snacks|veg|R|pavbhaji|1 plate|300|curry
peking_duck|Peking duck|Meat & seafood|non-veg|U|Duck, Peking|1 portion|140|meat
pho|Pho|Soups|non-veg|U|Soup, pho, with meat|1 large bowl|490|soup
pineapple|Pineapple|Fruit & veg|veg|U|Pineapple, raw|1 cup, chunks|165|pieces
poha|Poha|Indian breakfast|veg|I|BFP045|1 plate|150|rice
pomegranate|Pomegranate|Fruit & veg|veg|U|Pomegranate, raw|1 cup, seeds|175|pieces
pork_chop|Pork chop|Meat & seafood|non-veg|U|Pork, chop, NS as to fat eaten|1 chop|150|meat
prime_rib|Prime rib|Meat & seafood|non-veg|U|Beef, steak, ribeye, lean and fat eaten|1 slice|240|meat
pulled_pork_sandwich|Pulled pork sandwich|Sandwiches & wraps|non-veg|U|Barbecue pork sandwich, on white bun|1 sandwich|180|sandwich
raita|Raita|Sauces & sides|veg|I|OSR090|1 bowl|150|curry
rajma|Rajma|Indian mains|veg|I|ASC165|1 bowl|200|curry
ramen|Ramen|Pasta & noodles|non-veg|U|Ramen bowl, NFS|1 bowl|490|soup
ras_malai|Ras malai|Indian sweets|veg|I|BFP393|2 pieces|120|curry
rasgulla|Rasgulla|Indian sweets|veg|I|BFP392|2 pieces|100|sweet
ravioli|Ravioli|Pasta & noodles|egg|U|Ravioli, cheese-filled, with tomato sauce|1 plate|250|noodles
red_velvet_cake|Red velvet cake|Desserts|egg|U|Cake or cupcake, red velvet|1 slice|120|cake
sabudana_khichdi|Sabudana khichdi|Indian breakfast|veg|I|OSR099|1 bowl|200|rice
samosa|Samosa|Indian snacks|veg|U|Samosa|1 large|100|snack
sashimi|Sashimi|Meat & seafood|non-veg|R|sashimi|6 slices|120|pieces
scallops|Scallops|Meat & seafood|non-veg|U|Scallops, baked or broiled|6 scallops|90|pieces
seaweed_salad|Seaweed salad|Salads|veg|U|Seaweed, cooked, fat added|1 cup|105|salad
sheera|Sheera / suji halwa|Indian sweets|veg|I|ASC293|1 bowl|120|curry
gajar_halwa|Gajar ka halwa|Indian sweets|veg|I|ASC295|1 bowl|150|curry
spaghetti_bolognese|Spaghetti bolognese|Pasta & noodles|non-veg|U|Pasta with tomato-based sauce and meat, home recipe|1 plate|300|noodles
spaghetti_carbonara|Spaghetti carbonara|Pasta & noodles|non-veg|U|Pasta with cream sauce and meat, restaurant|1 plate|300|noodles
spring_rolls|Spring rolls|Snacks|veg|U|Egg roll, meatless|2 rolls|128|snack
steak|Steak|Meat & seafood|non-veg|U|Beef, steak, NFS|1 steak|200|meat
sushi|Sushi|Meat & seafood|non-veg|U|Sushi, NFS|8 pieces|240|pieces
tacos|Tacos|Sandwiches & wraps|non-veg|U|Taco, NFS|2 tacos|210|snack
takoyaki|Takoyaki|Snacks|non-veg|U|Octopus|6 pieces|150|snack
tiramisu|Tiramisu|Desserts|egg|U|Tiramisu|1 piece|145|cake
tuna_tartare|Tuna tartare|Meat & seafood|non-veg|R|tunatartare|1 portion|120|meat
upma|Upma|Indian breakfast|veg|I|BFP039|1 bowl|180|rice
uttapam|Uttapam|Indian breakfast|veg|I|BFP152|1 uttapam|100|thickbread
veg_pulao|Vegetable pulao|Rice dishes|veg|I|ASC115|1 plate|250|rice
biryani|Biryani|Rice dishes|non-veg|I|ASC122|1 plate|300|rice
watermelon|Watermelon|Fruit & veg|veg|U|Watermelon, raw|1 cup, diced|150|fruit
white_rice|White rice (cooked)|Rice dishes|veg|U|Rice, white, cooked, no added fat|1 cup|158|rice
dumplings|Momos / dumplings|Snacks|veg|U|Wonton, dumpling or pot sticker, steamed|6 pieces|150|snack
gyoza|Gyoza|Snacks|non-veg|U|Wonton, dumpling or pot sticker, fried|6 pieces|120|snack
gobi_manchurian|Gobi manchurian|Indian snacks|veg|X|OSR111:3|1 plate|180|snack
instant_noodles|Instant noodles (Maggi style)|Pasta & noodles|veg|R|maggi|1 bowl|270|noodles
kulfi|Kulfi|Indian sweets|veg|R|kulfi|1 kulfi|80|sweet
chai|Chai (milk tea, sugar)|Drinks|veg|R|chai|1 cup|150|drink
lassi|Lassi (sweet)|Drinks|veg|R|lassi|1 glass|250|drink
jalebi|Jalebi|Indian sweets|veg|R|jalebi|3 pieces|90|snack
ghevar|Ghevar|Indian sweets|veg|R|ghevar|1 piece|100|sweet
mysore_pak|Mysore pak|Indian sweets|veg|R|mysorepak|2 pieces|60|sweet
modak|Modak (steamed)|Indian sweets|veg|R|modak|2 pieces|80|sweet
chole_bhature|Chole bhature|Indian mains|veg|R|cholebhature|1 plate|350|snack
puri_bhaji|Puri bhaji|Indian breakfast|veg|R|puribhaji|1 plate|260|snack
vada_pav|Vada pav|Indian snacks|veg|R|vadapav|1 piece|130|sandwich
misal_pav|Misal pav|Indian snacks|veg|R|misalpav|1 plate|300|curry
pani_puri|Pani puri|Indian snacks|veg|R|panipuri|6 pieces|150|snack
fish_and_chips|Fish and chips|Meat & seafood|non-veg|R|fishchips|1 plate|300|pieces
poutine|Poutine|Snacks|veg|R|poutine|1 plate|300|pieces
strawberry_shortcake|Strawberry shortcake|Desserts|egg|R|shortcake|1 piece|160|cake
shrimp_and_grits|Shrimp and grits|Meat & seafood|non-veg|R|shrimpgrits|1 bowl|300|curry
croque_madame|Croque madame|Sandwiches & wraps|non-veg|R|croque|1 sandwich|220|sandwich
lobster_roll_sandwich|Lobster roll|Sandwiches & wraps|non-veg|R|lobsterroll|1 roll|170|sandwich
""".strip().splitlines():
    add(*[int(x) if i == 7 else x for i, x in enumerate(l.split("|"))])
# names whose exact FNDDS wording needs a search
def find(pat): 
    c = [n for n in F if re.search(pat, n, re.I) and F[n][1]]
    if not c: raise SystemExit("no match " + pat)
    return sorted(c, key=len)[0]
add("pizza", "Pizza", "Pizza", V, "U", find("^Pizza, cheese.*(restaurant|fast food).*(medium|regular|NS)"), "2 slices", 215, "pizza")
add("risotto", "Risotto", "Rice dishes", V, "U", find("^(Risotto|Rice, white, with cheese|Rice.*cheese)"), "1 plate", 250, "rice")
add("grilled_salmon", "Grilled salmon", "Meat & seafood", N, "U", find("^Fish, salmon, (grilled|baked)"), "1 fillet", 140, "meat")
add("waffles", "Waffles", "Breakfast", E, "U", find("^Waffle, (NFS|plain)"), "2 waffles", 150, "thickbread")
# foods the model does not recognise, offered for manual entry
for k, n, g, d, pat, s, w, fm in [
 ("boiled_egg","Boiled egg","Breakfast",E,"^Egg, whole, boiled","1 egg",50,"meat"),("milk_whole","Milk, whole","Drinks",V,"^Milk, whole$","1 glass",244,"drink"),
 ("curd_plain","Curd / plain yogurt","Sauces & sides",V,"^Yogurt, whole milk, plain|^Yogurt, NS as to type of milk, plain","1 bowl",150,"curry"),
 ("brown_rice","Brown rice (cooked)","Rice dishes",V,"^Rice, brown, cooked, (no|as)","1 cup",196,"rice"),("white_bread","Bread, white","Breakfast",V,"^Bread, white$","2 slices",56,"thickbread"),
 ("wheat_bread","Bread, whole wheat","Breakfast",V,"^Bread, whole wheat$","2 slices",64,"thickbread"),("oatmeal","Oatmeal, cooked","Breakfast",V,"^Oatmeal, NFS|^Oatmeal, regular","1 bowl",240,"curry"),
 ("plain_dosa","Plain dosa","Indian breakfast",V,"^Dosa, plain","1 medium",80,"dosa"),("paneer","Paneer","Sauces & sides",V,"^Cheese, paneer","1 portion",60,"pieces"),
 ("puri","Puri","Indian breads",V,"^Bread, puri","2 puri",72,"flatbread"),("tomato","Tomato, raw","Fruit & veg",V,"^Tomatoes, raw","1 medium",120,"fruit"),
 ("carrot","Carrot, raw","Fruit & veg",V,"^Carrots, raw$","1 medium",60,"fruit"),("papaya","Papaya","Fruit & veg",V,"^Papaya, raw","1 cup",145,"fruit"),("guava","Guava","Fruit & veg",V,"^Guava, raw","1 fruit",90,"fruit"),
 ("almonds","Almonds","Snacks",V,"^Almonds, (NFS|unsalted|unroasted)","1 handful",28,"pieces"),("peanuts","Peanuts, roasted","Snacks",V,"^Peanuts, (NFS|roasted)","1 handful",28,"pieces"),
 ("coffee_milk","Coffee with milk","Drinks",V,"^Coffee, Latte$","1 cup",240,"drink"),("orange_juice","Orange juice","Drinks",V,"^Orange juice, 100%, NFS","1 glass",248,"drink"),("cola","Cola","Drinks",V,"^Soft drink, cola$","1 can",330,"drink"),
 ("grilled_chicken","Grilled chicken breast","Meat & seafood",N,"^Chicken breast, (grilled|baked).*not eaten","1 breast",120,"meat"),("potato_chips","Potato chips","Snacks",V,"^Potato chips, (NFS|plain)","1 packet",28,"pieces"),
 ("cookies","Cookies","Desserts",E,"^Cookie, NFS","3 cookies",45,"sweet"),("chocolate","Milk chocolate","Desserts",V,"^(Candy, chocolate|Chocolate, milk|Milk chocolate)|chocolate candy","1 small bar",40,"sweet"),
 ("sambar_x","Sambar","Indian mains",V,None,"1 bowl",200,"curry")]:
    add(k.replace("_x", ""), n, g, d, "I" if pat is None else "U", "ASC167" if pat is None else find(pat), s, w, fm)

REC = {
 "creme": ({"cream": 100, "milk": 40, "sugar": 25, "Egg omelet or scrambled egg, no added fat": 30}, None),
 "panna": ({"cream": 100, "milk": 100, "sugar": 25, "gelatine": 2}, None),
 "maggi": ({"water": 200, (460, 9.5, 62, 19, 3): 70}, None), "kulfi": ({"milk": 250, "sugar": 25, "cream": 20}, 125),
 "chai": ({"milk": 75, "water": 70, "sugar": 8}, None), "lassi": ({"curd": 160, "water": 60, "sugar": 20}, None),
 "jalebi": ({"maida": 100, "water": 70, "oil": 35, "sugar": 170}, None), "ghevar": ({"maida": 100, "ghee": 60, "sugar": 120, "water": 40}, None),
 "mysorepak": ({"besan": 100, "sugar": 200, "ghee": 180, "water": 20}, None),
 "modak": ({"rice flour": 100, "water": 110, "coconut": 100, "jaggery": 80}, None)}
RAW_FISH = (135, 22, 0, 4.8, 0)
def calc(ref):
    b = {"pavbhaji": {"bun": 100, ind("OSR112"): 200}, "sashimi": {RAW_FISH: 120},
     "caprese": {(300, 22, 2.2, 22, 0): 85, "Tomatoes, raw": 90, "oil": 5},
     "cholebhature": {ind("ASC162"): 200, "Bread, puri": 150}, "puribhaji": {"Bread, puri": 110, ind("BFP239"): 150},
     "vadapav": {"bun": 60, "Vada": 60, ind("OSR098"): 10}, "misalpav": {"bun": 90, ind("ASC161"): 190, "Pakora": 20},
     "panipuri": {"Bread, puri": 40, ind("ASC178"): 50, "water": 60}, "fishchips": {"Fish, NS as to type, fried": 160, "Potato, french fries, NFS": 140},
     "poutine": {"Potato, french fries, NFS": 200, "Cheese, NFS": 40, (53, 1.6, 5.6, 2.8, .3): 60},
     "shortcake": {(290, 5.4, 49, 7.8, .9): 60, (32, .7, 7.7, .3, 2): 70, "cream": 30},
     "shrimpgrits": {"Shrimp, NFS": 100, "Grits, NFS": 170, "Cheese, NFS": 20, "oil": 5},
     "croque": {"Grilled cheese sandwich, NFS": 130, (145, 21, 1.5, 6, 0): 40, "Egg omelet or scrambled egg, NS as to fat": 50},
     "lobsterroll": {"Roll, white, hot dog bun": 60, "Lobster salad": 110},
     "tunatartare": {(109, 24, 0, .5, 0): 100, "Guacamole, NFS": 20, "oil": 3}}
    parts, cooked = (b[ref], None) if ref in b else REC[ref]
    txt = "; ".join(f"{n if isinstance(n, str) else 'reference item %d kcal/100 g' % n[0]} {g} g" for n, g in parts.items())
    return recipe(parts, cooked), txt + (f"; cooked down to {cooked} g" if cooked else "")

def main():
    miss = [c for c in CLASSES if c != NOT_FOOD and c not in T]
    assert not miss, miss
    out = os.path.join(HERE, "../app/data/nutrition.csv"); os.makedirs(os.path.dirname(out), exist_ok=True)
    rows = []
    for k, (name, grp, diet, kind, ref, serve, g, form, _) in sorted(T.items(), key=lambda x: x[1][0].lower()):
        if kind == "U": v, src, r = u(ref), "USDA FNDDS 2021-2023", ref
        elif kind == "I": v, src, r = ind(ref), "Indian Nutrient Databank", f"{ref} {I[ref][0].strip()}"
        elif kind == "X":
            c, own = ref.split(":"); v, src, r = unfry(c, float(own)), "Indian Nutrient Databank, frying oil corrected", f"{c} {I[c][0].strip()}"
        else: v, r = calc(ref); src = "Recipe calculation"
        at = 4 * v[1] + 4 * v[2] + 9 * v[3]
        if abs(at - v[0]) > max(25, .15 * v[0]): print("check energy", k, [round(x, 1) for x in v], round(at))
        rows.append([k, name, grp, diet, *[round(x, 1) for x in v], serve, g, FORM[form], int(k in CLASSES), src, r])
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow("food_key food_name food_group diet calories_per_100g protein_per_100g carbohydrates_per_100g fat_per_100g fibre_per_100g serving_label serving_grams grams_per_cm2 recognised source source_ref".split()); w.writerows(rows)
    print(len(rows), "foods,", sum(r[12] for r in rows), "recognised by the model")
main()
