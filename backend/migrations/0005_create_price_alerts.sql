ALTER TABLE product_watches
    ADD COLUMN IF NOT EXISTS target_reached BOOLEAN NOT NULL DEFAULT FALSE;

CREATE TABLE IF NOT EXISTS price_alerts (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    watch_id INTEGER REFERENCES product_watches(id) ON DELETE SET NULL,
    product_name VARCHAR(200) NOT NULL,
    product_url VARCHAR(2048) NOT NULL,
    price NUMERIC(12, 2) NOT NULL CHECK (price > 0),
    target_price NUMERIC(12, 2) NOT NULL CHECK (target_price > 0),
    currency VARCHAR(3) NOT NULL CHECK (length(currency) = 3),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    read_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS ix_price_alerts_user_id
    ON price_alerts(user_id);
CREATE INDEX IF NOT EXISTS ix_price_alerts_user_created
    ON price_alerts(user_id, created_at);
