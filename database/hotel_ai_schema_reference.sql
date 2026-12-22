-- HotelAI domain schema reference (MySQL 8, InnoDB, utf8mb4)
-- Generated from the Django models for documentation/ERD review.
-- Do NOT run this before `python manage.py migrate`; use Django migrations
-- (`python manage.py migrate`) to create all tables including auth/admin/sessions.

CREATE TABLE IF NOT EXISTS `accounts_user` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `password` VARCHAR(128) NOT NULL,
  `last_login` DATETIME(6) NULL,
  `is_superuser` TINYINT(1) NOT NULL,
  `username` VARCHAR(150) NOT NULL UNIQUE,
  `first_name` VARCHAR(150) NOT NULL,
  `last_name` VARCHAR(150) NOT NULL,
  `email` VARCHAR(254) NOT NULL,
  `is_staff` TINYINT(1) NOT NULL,
  `is_active` TINYINT(1) NOT NULL,
  `date_joined` DATETIME(6) NOT NULL,
  `role` VARCHAR(20) NOT NULL,
  `phone_number` VARCHAR(20) NOT NULL,
  `preferences` JSON NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `rooms_roomcategory` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `name` VARCHAR(50) NOT NULL UNIQUE,
  `description` LONGTEXT NOT NULL,
  `base_price` DECIMAL(10, 2) NOT NULL,
  `capacity` SMALLINT UNSIGNED NOT NULL,
  `facilities` JSON NOT NULL,
  PRIMARY KEY (`id`),
  CONSTRAINT `rooms_roomcategory_capacity_nonneg` CHECK (`capacity` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `rooms_room` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `number` VARCHAR(10) NOT NULL UNIQUE,
  `floor` SMALLINT UNSIGNED NOT NULL,
  `status` VARCHAR(20) NOT NULL,
  `notes` VARCHAR(255) NOT NULL,
  `category_id` BIGINT NOT NULL,
  PRIMARY KEY (`id`),
  KEY `rooms_room_category_id_idx` (`category_id`),
  CONSTRAINT `rooms_room_category_fk`
    FOREIGN KEY (`category_id`) REFERENCES `rooms_roomcategory` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `reservations_reservation` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `check_in` DATE NOT NULL,
  `check_out` DATE NOT NULL,
  `guests` SMALLINT UNSIGNED NOT NULL,
  `status` VARCHAR(20) NOT NULL,
  `total_price` DECIMAL(12, 2) NOT NULL,
  `created_at` DATETIME(6) NOT NULL,
  `updated_at` DATETIME(6) NOT NULL,
  `room_id` BIGINT NOT NULL,
  `user_id` BIGINT NOT NULL,
  PRIMARY KEY (`id`),
  KEY `reservation_room_id_e40fb5_idx` (`room_id`, `check_in`, `check_out`),
  KEY `reservations_reservation_user_id_idx` (`user_id`),
  CONSTRAINT `reservation_checkout_after_checkin` CHECK (`check_out` > `check_in`),
  CONSTRAINT `reservations_reservation_room_fk`
    FOREIGN KEY (`room_id`) REFERENCES `rooms_room` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `reservations_reservation_user_fk`
    FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `payments_invoice` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `number` VARCHAR(30) NOT NULL UNIQUE,
  `subtotal` DECIMAL(12, 2) NOT NULL,
  `tax` DECIMAL(12, 2) NOT NULL,
  `total` DECIMAL(12, 2) NOT NULL,
  `issued_at` DATETIME(6) NOT NULL,
  `reservation_id` BIGINT NOT NULL UNIQUE,
  PRIMARY KEY (`id`),
  CONSTRAINT `payments_invoice_reservation_fk`
    FOREIGN KEY (`reservation_id`) REFERENCES `reservations_reservation` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `payments_payment` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `amount` DECIMAL(12, 2) NOT NULL,
  `method` VARCHAR(10) NOT NULL,
  `status` VARCHAR(10) NOT NULL,
  `reference` VARCHAR(100) NOT NULL,
  `created_at` DATETIME(6) NOT NULL,
  `recorded_by_id` BIGINT NOT NULL,
  `reservation_id` BIGINT NOT NULL,
  PRIMARY KEY (`id`),
  KEY `payments_payment_recorded_by_id_idx` (`recorded_by_id`),
  KEY `payments_payment_reservation_id_idx` (`reservation_id`),
  CONSTRAINT `payment_amount_positive` CHECK (`amount` > 0),
  CONSTRAINT `payments_payment_recorded_by_fk`
    FOREIGN KEY (`recorded_by_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `payments_payment_reservation_fk`
    FOREIGN KEY (`reservation_id`) REFERENCES `reservations_reservation` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `reviews_review` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `rating` SMALLINT UNSIGNED NOT NULL,
  `text` LONGTEXT NOT NULL,
  `sentiment` VARCHAR(15) NOT NULL,
  `sentiment_confidence` DOUBLE NULL,
  `is_synthetic` TINYINT(1) NOT NULL,
  `created_at` DATETIME(6) NOT NULL,
  `reservation_id` BIGINT NULL,
  `user_id` BIGINT NOT NULL,
  PRIMARY KEY (`id`),
  KEY `reviews_review_reservation_id_idx` (`reservation_id`),
  KEY `reviews_review_user_id_idx` (`user_id`),
  CONSTRAINT `reviews_review_reservation_fk`
    FOREIGN KEY (`reservation_id`) REFERENCES `reservations_reservation` (`id`) ON DELETE SET NULL,
  CONSTRAINT `reviews_review_user_fk`
    FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
