ALTER TABLE class_types ADD COLUMN calories INTEGER NOT NULL DEFAULT 300;
ALTER TABLE class_types RENAME COLUMN calories TO calories_burned;
ALTER TABLE class_types ADD CONSTRAINT calories_check CHECK (calories_burned > 0);
ALTER TABLE class_types ALTER COLUMN description TYPE TEXT;

UPDATE class_types
SET calories_burned = 550
WHERE level = 'высокий';

UPDATE class_types
SET calories_burned = 180
WHERE class_name IN ('Йога', 'Стретчинг');

INSERT INTO halls (hall_name, capacity) VALUES ('Лишний зал', 1);

DELETE FROM halls
WHERE hall_name = 'Лишний зал';
