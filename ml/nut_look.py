import csv,re,openpyxl,sys,json
d='ref/fndds/FoodData_Central_survey_food_csv_2024-10-31/'
food={r['fdc_id']:r['description'] for r in csv.DictReader(open(d+'food.csv'))}
N={'1008':'kcal','1003':'p','1005':'c','1004':'f','1079':'fb'}
nut={r['id']:r['nutrient_nbr'] for r in csv.DictReader(open(d+'nutrient.csv'))}
v={}
for r in csv.DictReader(open(d+'food_nutrient.csv')):
    if r['nutrient_id'] in N: v.setdefault(r['fdc_id'],{})[N[r['nutrient_id']]]=float(r['amount'])
if not v or len(next(iter(v.values())))<5: 
    M={'208':'kcal','203':'p','205':'c','204':'f','291':'fb'}
    for r in csv.DictReader(open(d+'food_nutrient.csv')):
        k=M.get(r['nutrient_id'])
        if k: v.setdefault(r['fdc_id'],{})[k]=float(r['amount'])
por={}
for r in csv.DictReader(open(d+'food_portion.csv')): por.setdefault(r['fdc_id'],[]).append((r['portion_description'],float(r['gram_weight'])))
F={}
for i,n in food.items(): F.setdefault(n,(i,v.get(i),por.get(i,[])))
ws=openpyxl.load_workbook('ref/indb/INDB.xlsx',read_only=True).worksheets[0]
R=list(ws.iter_rows(values_only=True)); H=R[0]
I={}
for r in R[1:]:
    x=dict(zip(H,r)); g=None
    try: g=100*x['unit_serving_energy_kcal']/x['energy_kcal']
    except Exception: pass
    I[x['food_code']]=(x['food_name'],dict(kcal=x['energy_kcal'],p=x['protein_g'],c=x['carb_g'],f=x['fat_g'],fb=x['fibre_g']),x['servings_unit'],g)
