CREATE TABLE IF NOT EXISTS product_watches (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    product_url VARCHAR(2048) NOT NULL,
    target_price NUMERIC(12, 2) NOT NULL CHECK (target_price > 0),
    currency VARCHAR(3) NOT NULL CHECK (length(currency) = 3),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_product_watches_user_id ON product_watches(user_id);
CREATE INDEX IF NOT EXISTS ix_product_watches_user_created
    ON product_watches(user_id, created_at);
