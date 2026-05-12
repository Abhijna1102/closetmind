CREATE TABLE users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    email VARCHAR(255) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(40) NOT NULL DEFAULT 'user',
    profile_photo VARCHAR(500) NOT NULL DEFAULT '',
    style_preferences TEXT NOT NULL DEFAULT '',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE wardrobe_items (
    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    type VARCHAR(100) NOT NULL,
    color VARCHAR(100) NOT NULL,
    style VARCHAR(100) NOT NULL,
    image_path VARCHAR(500) NOT NULL,
    label VARCHAR(150) NOT NULL,
    category_group VARCHAR(40) NOT NULL DEFAULT 'western',
    season VARCHAR(80) NOT NULL DEFAULT 'all-season',
    fabric VARCHAR(80) NOT NULL DEFAULT 'unknown',
    tags TEXT NOT NULL DEFAULT '[]',
    is_favorite INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE user_profiles (
    profile_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL DEFAULT '',
    gender_identity VARCHAR(50) NOT NULL DEFAULT 'women',
    style_identity VARCHAR(100) NOT NULL DEFAULT 'casual',
    bio TEXT NOT NULL DEFAULT '',
    photo_path VARCHAR(500) NOT NULL DEFAULT '',
    undertone VARCHAR(50) NOT NULL DEFAULT 'neutral',
    season VARCHAR(100) NOT NULL DEFAULT 'Soft Autumn',
    contrast_level VARCHAR(50) NOT NULL DEFAULT 'medium',
    best_colors TEXT NOT NULL DEFAULT '[]',
    avoid_colors TEXT NOT NULL DEFAULT '[]',
    validation_status VARCHAR(40) NOT NULL DEFAULT 'pending',
    celebrity_inspiration TEXT NOT NULL DEFAULT '[]',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE agent_memories (
    memory_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    occasion VARCHAR(120) NOT NULL,
    style_preference VARCHAR(120) NOT NULL,
    weather_summary TEXT NOT NULL,
    outfit_json TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE outfit_history (
    history_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    worn_on DATE NOT NULL,
    occasion VARCHAR(120) NOT NULL,
    style_preference VARCHAR(120) NOT NULL,
    top_item_id INTEGER,
    bottom_item_id INTEGER,
    shoes_item_id INTEGER,
    accessory_item_ids TEXT NOT NULL DEFAULT '[]',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE designer_clients (
    link_id INTEGER PRIMARY KEY AUTOINCREMENT,
    designer_id INTEGER NOT NULL,
    client_user_id INTEGER NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(designer_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY(client_user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE designer_recommendations (
    recommendation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    designer_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    title VARCHAR(180) NOT NULL DEFAULT 'Curated Look',
    notes TEXT NOT NULL DEFAULT '',
    moodboard TEXT NOT NULL DEFAULT '[]',
    schedule_for VARCHAR(50) NOT NULL DEFAULT '',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(designer_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
);
