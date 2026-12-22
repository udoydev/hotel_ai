-- HotelAI MySQL 8 database & user setup script
-- Run this as MySQL root BEFORE running `python manage.py migrate`.
-- Replace 'REPLACE_WITH_STRONG_PASSWORD' with your own strong password,
-- and put the same password in backend/.env (DB_PASSWORD).

CREATE DATABASE IF NOT EXISTS hotel_ai_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'hotel_user'@'localhost'
  IDENTIFIED BY 'REPLACE_WITH_STRONG_PASSWORD';
CREATE USER IF NOT EXISTS 'hotel_user'@'127.0.0.1'
  IDENTIFIED BY 'REPLACE_WITH_STRONG_PASSWORD';

GRANT ALL PRIVILEGES ON hotel_ai_db.* TO 'hotel_user'@'localhost', 'hotel_user'@'127.0.0.1';

-- Required so `python manage.py test` can create Django's temporary test database:
GRANT ALL PRIVILEGES ON `test\_hotel\_ai\_db`.* TO 'hotel_user'@'localhost', 'hotel_user'@'127.0.0.1';

-- After running this script:
--   cd backend
--   python manage.py migrate
--   python manage.py seed_demo
--   python manage.py test -v 2
--   python manage.py runserver
