-- Kịch bản khởi tạo CSDL MySQL cho dự án Snake Game - Pyfive
-- Chạy 1 lần: mysql -u root -p < sql/schema.sql

CREATE DATABASE IF NOT EXISTS snake_pyfive
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE snake_pyfive;

-- 1. Bảng lưu hồ sơ người chơi nhanh (không dùng mật khẩu, dễ mở rộng về sau)
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(20) NOT NULL UNIQUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Bảng lưu kết quả & xếp hạng điểm cao (liên kết logic qua user_id, không đặt FK cứng)
CREATE TABLE IF NOT EXISTS highscores (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NULL,
  player_name VARCHAR(20) NOT NULL,
  score INT NOT NULL,
  snake_length INT NOT NULL,
  duration_sec INT NOT NULL,
  mode ENUM('CLASSIC', 'WRAP', 'OBSTACLE') NOT NULL,
  difficulty ENUM('EASY', 'MEDIUM', 'HARD') NOT NULL,
  played_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_rank (mode, difficulty, score DESC, duration_sec ASC),
  INDEX idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Bảng lưu cấu hình trò chơi theo từng người chơi (mặc định user_id = 1, không đặt FK cứng)
CREATE TABLE IF NOT EXISTS settings (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  theme ENUM('light', 'dark') NOT NULL DEFAULT 'light',
  grid_size TINYINT NOT NULL DEFAULT 20,
  show_grid BOOLEAN NOT NULL DEFAULT TRUE,
  sound_on BOOLEAN NOT NULL DEFAULT TRUE,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Bảng lưu các bản đồ chướng ngại vật (chế độ OBSTACLE)
CREATE TABLE IF NOT EXISTS maps (
  id VARCHAR(32) PRIMARY KEY,
  name VARCHAR(60) NOT NULL,
  grid_size TINYINT NOT NULL DEFAULT 20,
  obstacles_json JSON NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Dữ liệu khởi tạo mặc định (an toàn khi chạy lại nhiều lần)
INSERT IGNORE INTO users (id, username)
VALUES (1, 'Player1');

INSERT IGNORE INTO settings (id, user_id, theme, grid_size, show_grid, sound_on)
VALUES (1, 1, 'light', 20, TRUE, TRUE);

INSERT IGNORE INTO maps (id, name, grid_size, obstacles_json) VALUES
(
  'cross_center',
  'Chữ thập giữa sân',
  20,
  '[[9,7],[9,8],[9,9],[9,10],[9,11],[7,9],[8,9],[10,9],[11,9]]'
),
(
  'four_pillars',
  'Bốn trụ góc',
  20,
  '[[5,6],[6,6],[5,7],[13,6],[14,6],[14,7],[5,13],[5,14],[6,14],[14,13],[13,14],[14,14]]'
),
(
  'twin_walls',
  'Hai bức tường song song',
  20,
  '[[6,6],[6,7],[6,8],[6,9],[6,10],[6,11],[6,12],[13,6],[13,7],[13,8],[13,9],[13,10],[13,11],[13,12]]'
);
