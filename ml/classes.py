"""Class list and the mapping from each public dataset onto it."""
FOOD101 = """apple_pie baby_back_ribs baklava beef_carpaccio beef_tartare beet_salad beignets bibimbap bread_pudding
breakfast_burrito bruschetta caesar_salad cannoli caprese_salad carrot_cake ceviche cheese_plate cheesecake chicken_curry
chicken_quesadilla chicken_wings chocolate_cake chocolate_mousse churros clam_chowder club_sandwich crab_cakes creme_brulee
croque_madame cup_cakes deviled_eggs donuts dumplings edamame eggs_benedict escargots falafel filet_mignon fish_and_chips
foie_gras french_fries french_onion_soup french_toast fried_calamari fried_rice frozen_yogurt garlic_bread gnocchi
greek_salad grilled_cheese_sandwich grilled_salmon guacamole gyoza hamburger hot_and_sour_soup hot_dog huevos_rancheros
hummus ice_cream lasagna lobster_bisque lobster_roll_sandwich macaroni_and_cheese macarons miso_soup mussels nachos omelette
onion_rings oysters pad_thai paella pancakes panna_cotta peking_duck pho pizza pork_chop poutine prime_rib
pulled_pork_sandwich ramen ravioli red_velvet_cake risotto samosa sashimi scallops seaweed_salad shrimp_and_grits
spaghetti_bolognese spaghetti_carbonara spring_rolls steak strawberry_shortcake sushi tacos takoyaki tiramisu
tuna_tartare waffles""".split()
assert len(FOOD101) == 101

# SohlHealth/enhanced-indian-food-classification (CC-BY-4.0): label -> our class
SOHL = {k: k for k in """chole_bhature dal_makhani jalebi idli chapati chai masala_dosa dhokla palak_paneer biryani
bhindi_masala poha white_rice pakode samosa kulfi kadai_paneer fried_rice pav_bhaji gulab_jamun butter_naan ghevar
lassi fish_curry kebab chicken_curry kheer dum_aloo ras_malai coconut_chutney green_chutney aloo_gobi mutton_curry
modak pizza""".split()}
SOHL.update(shahi_paneer="paneer_butter_masala", chole="chana_masala", momos="dumplings", burger="hamburger",
            kaathi_rolls="kathi_roll", aloo_masala="aloo_masala", rajma_curry="rajma", paani_puri="pani_puri")

# snow3751/Indian_food_images (web-collected; no licence stated): folder -> our class
SNOW = {
 "aloo_paratha": "paratha", "paratha": "paratha", "medu vada": "medu_vada", "uttapam": "uttapam", "vada pav": "vada_pav",
 "puri_bhaji": "puri_bhaji", "sabudana_khichdi": "sabudana_khichdi", "misal_pav": "misal_pav", "banana": "banana",
 "apple": "apple", "orange": "orange", "watermelon": "watermelon", "mango": "mango", "grape": "grapes",
 "pomegranate": "pomegranate", "pineapple": "pineapple", "rasgulla": "rasgulla", "khichdi": "khichdi",
 "dal_khichdi": "khichdi", "vermicelli_upma": "upma", "paneer butter masala": "paneer_butter_masala",
 "butter chicken": "butter_chicken", "chicken tikka masala": "butter_chicken", "chicken tikka": "chicken_tikka",
 "vegetable_polav": "veg_pulao", "toor_daal": "dal_tadka", "dal tadka": "dal_tadka", "anda_curry": "egg_curry",
 "bhel puri": "bhel_sev_puri", "sev_puri": "bhel_sev_puri", "sheera": "sheera", "mysore pak": "mysore_pak",
 "besan laddu": "laddu", "gajar ka halwa": "gajar_halwa", "boondi_rayta": "raita", "rajma": "rajma",
 "kachori": "kachori", "maggie_noodles": "instant_noodles", "gobi manchurian": "gobi_manchurian",
 "aloo gobi": "aloo_gobi", "chana masala": "chana_masala", "rice cooked": "white_rice", "cucumber": "cucumber",
 "dahi_vada": "dahi_vada", "fish_curry": "fish_curry", "kheer": "kheer", "fish_fry": "fish_fry", "corn": "corn",
 "dhokla": "dhokla", "poha": "poha", "gulab jamun": "gulab_jamun", "ras malai": "ras_malai",
 "paani puri": "pani_puri", "pani puri": "pani_puri", "modak": "modak",
}
NOT_FOOD = "not_food"
CLASSES = sorted(set(FOOD101) | set(SOHL.values()) | set(SNOW.values())) + [NOT_FOOD]
