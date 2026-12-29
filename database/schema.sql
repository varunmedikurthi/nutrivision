-- NutriVision database, PostgreSQL 14 or later.

-- setup_postgres.py creates all of this for you. To do it by hand, connect to an empty database and run this file,

-- then load the nutrition data with:  python -m app.seed

CREATE TYPE meal_type AS ENUM ('breakfast', 'lunch', 'snack', 'dinner');

CREATE TYPE weight_source AS ENUM ('assumed', 'reference', 'manual');

CREATE TABLE users (
    user_id SERIAL NOT NULL, 
    name VARCHAR(80) NOT NULL, 
    email VARCHAR(190) NOT NULL, 
    password_hash VARCHAR(255) NOT NULL, 
    calorie_goal INTEGER NOT NULL, 
    protein_goal INTEGER NOT NULL, 
    carbohydrate_goal INTEGER NOT NULL, 
    fat_goal INTEGER NOT NULL, 
    fibre_goal INTEGER NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (user_id), 
    UNIQUE (email)
);

CREATE TABLE food_items (
    food_id SERIAL NOT NULL, 
    food_key VARCHAR(60) NOT NULL, 
    food_name VARCHAR(120) NOT NULL, 
    food_group VARCHAR(40) NOT NULL, 
    diet VARCHAR(10) NOT NULL, 
    calories_per_100g DOUBLE PRECISION NOT NULL, 
    protein_per_100g DOUBLE PRECISION NOT NULL, 
    carbohydrates_per_100g DOUBLE PRECISION NOT NULL, 
    fat_per_100g DOUBLE PRECISION NOT NULL, 
    fibre_per_100g DOUBLE PRECISION NOT NULL, 
    serving_label VARCHAR(40) NOT NULL, 
    serving_grams DOUBLE PRECISION NOT NULL, 
    grams_per_cm2 DOUBLE PRECISION NOT NULL, 
    recognised BOOLEAN NOT NULL, 
    source VARCHAR(80) NOT NULL, 
    source_ref VARCHAR(255) NOT NULL, 
    PRIMARY KEY (food_id), 
    UNIQUE (food_key)
);

CREATE INDEX ix_food_items_food_name ON food_items (food_name);

CREATE TABLE meal_records (
    meal_id SERIAL NOT NULL, 
    user_id INTEGER NOT NULL, 
    meal_date DATE NOT NULL, 
    meal_type meal_type NOT NULL, 
    image_path VARCHAR(80), 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (meal_id), 
    FOREIGN KEY(user_id) REFERENCES users (user_id) ON DELETE CASCADE, 
    UNIQUE (image_path)
);

CREATE INDEX ix_meal_user_date ON meal_records (user_id, meal_date);

CREATE TABLE meal_items (
    meal_item_id SERIAL NOT NULL, 
    meal_id INTEGER NOT NULL, 
    food_id INTEGER NOT NULL, 
    predicted_food_id INTEGER, 
    estimated_weight DOUBLE PRECISION NOT NULL, 
    weight_source weight_source NOT NULL, 
    estimated_calories DOUBLE PRECISION NOT NULL, 
    confidence_score DOUBLE PRECISION, 
    PRIMARY KEY (meal_item_id), 
    FOREIGN KEY(meal_id) REFERENCES meal_records (meal_id) ON DELETE CASCADE, 
    FOREIGN KEY(food_id) REFERENCES food_items (food_id), 
    FOREIGN KEY(predicted_food_id) REFERENCES food_items (food_id)
);

CREATE INDEX ix_meal_items_meal_id ON meal_items (meal_id);
