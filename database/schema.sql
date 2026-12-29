-- NutriVision database, MySQL 8.0 or later.
-- Run as an administrator:   mysql -u root -p < database/schema.sql
-- Then load the nutrition data:   flask --app run init-db

CREATE DATABASE IF NOT EXISTS nutrivision CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE nutrivision;

CREATE TABLE IF NOT EXISTS `Food_Items` (
    food_id INTEGER NOT NULL AUTO_INCREMENT, 
    food_key VARCHAR(60) NOT NULL, 
    food_name VARCHAR(120) NOT NULL, 
    food_group VARCHAR(40) NOT NULL, 
    diet VARCHAR(10) NOT NULL, 
    calories_per_100g FLOAT NOT NULL, 
    protein_per_100g FLOAT NOT NULL, 
    carbohydrates_per_100g FLOAT NOT NULL, 
    fat_per_100g FLOAT NOT NULL, 
    fibre_per_100g FLOAT NOT NULL, 
    serving_label VARCHAR(40) NOT NULL, 
    serving_grams FLOAT NOT NULL, 
    grams_per_cm2 FLOAT NOT NULL, 
    recognised BOOL NOT NULL, 
    source VARCHAR(80) NOT NULL, 
    source_ref VARCHAR(255) NOT NULL, 
    PRIMARY KEY (food_id), 
    UNIQUE (food_key),
    INDEX ix_Food_Items_food_name (food_name)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS `Users` (
    user_id INTEGER NOT NULL AUTO_INCREMENT, 
    name VARCHAR(80) NOT NULL, 
    email VARCHAR(190) NOT NULL, 
    password_hash VARCHAR(255) NOT NULL, 
    calorie_goal INTEGER NOT NULL, 
    protein_goal INTEGER NOT NULL, 
    carbohydrate_goal INTEGER NOT NULL, 
    fat_goal INTEGER NOT NULL, 
    fibre_goal INTEGER NOT NULL, 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (user_id), 
    UNIQUE (email)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS `Meal_Records` (
    meal_id INTEGER NOT NULL AUTO_INCREMENT, 
    user_id INTEGER NOT NULL, 
    meal_date DATE NOT NULL, 
    meal_type ENUM('breakfast','lunch','snack','dinner') NOT NULL, 
    image_path VARCHAR(80), 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (meal_id), 
    FOREIGN KEY(user_id) REFERENCES `Users` (user_id) ON DELETE CASCADE,
    INDEX ix_meal_user_date (user_id, meal_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS `Meal_Items` (
    meal_item_id INTEGER NOT NULL AUTO_INCREMENT, 
    meal_id INTEGER NOT NULL, 
    food_id INTEGER NOT NULL, 
    predicted_food_id INTEGER, 
    estimated_weight FLOAT NOT NULL, 
    weight_source ENUM('assumed','reference','manual') NOT NULL, 
    estimated_calories FLOAT NOT NULL, 
    confidence_score FLOAT, 
    PRIMARY KEY (meal_item_id), 
    FOREIGN KEY(meal_id) REFERENCES `Meal_Records` (meal_id) ON DELETE CASCADE, 
    FOREIGN KEY(food_id) REFERENCES `Food_Items` (food_id), 
    FOREIGN KEY(predicted_food_id) REFERENCES `Food_Items` (food_id),
    INDEX ix_Meal_Items_meal_id (meal_id)
) ENGINE=InnoDB;
