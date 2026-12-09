CREATE TABLE IF NOT EXISTS "Категории" (
    "id_Категории" SERIAL PRIMARY KEY,
    "Название" VARCHAR(50) NOT NULL,
    "Описание" TEXT
);

CREATE TABLE IF NOT EXISTS "Пользователь" (
    "id_Пользователя" SERIAL PRIMARY KEY,
    "name" VARCHAR(20) NOT NULL,
    "email" VARCHAR(100) UNIQUE NOT NULL,
    "Дата_регистрации" DATE NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE IF NOT EXISTS "Рецепт" (
    "id_Рецепта" SERIAL PRIMARY KEY,
    "Название" VARCHAR(100) NOT NULL,
    "Сложность" VARCHAR(10) NOT NULL CHECK ("Сложность" IN ('Легко', 'Средне', 'Сложно')),
    "Инструкция" TEXT NOT NULL,
    "Кол_во_порций" SMALLINT NOT NULL CHECK ("Кол_во_порций" > 0),
    "id_Категории" INTEGER NOT NULL REFERENCES "Категории"("id_Категории") ON DELETE NO ACTION
);

CREATE TABLE IF NOT EXISTS "Ингредиент" (
    "id_Ингредиента" SERIAL PRIMARY KEY,
    "Название" VARCHAR(50) NOT NULL,
    "Единица_измерения" VARCHAR(10) NOT NULL
);

CREATE TABLE IF NOT EXISTS "Состав_рецепта" (
    "id_Рецепта" INTEGER NOT NULL REFERENCES "Рецепт"("id_Рецепта") ON DELETE CASCADE,
    "id_Ингредиента" INTEGER NOT NULL REFERENCES "Ингредиент"("id_Ингредиента") ON DELETE NO ACTION,
    "Количество" NUMERIC(5,2) NOT NULL CHECK ("Количество" > 0),
    PRIMARY KEY ("id_Рецепта", "id_Ингредиента")
);

CREATE TABLE IF NOT EXISTS "Избранное" (
    "id_Пользователя" INTEGER NOT NULL REFERENCES "Пользователь"("id_Пользователя") ON DELETE CASCADE,
    "id_Рецепта" INTEGER NOT NULL REFERENCES "Рецепт"("id_Рецепта") ON DELETE CASCADE,
    "Дата_добавления" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY ("id_Пользователя", "id_Рецепта")
);
