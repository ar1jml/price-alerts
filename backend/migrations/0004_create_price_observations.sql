CREATE TABLE IF NOT EXISTS price_observations (
    id SERIAL PRIMARY KEY,
    watch_id INTEGER NOT NULL REFERENCES product_watches(id) ON DELETE CASCADE,
    product_url VARCHAR(2048) NOT NULL,
    price NUMERIC(12, 2) NOT NULL CHECK (price > 0),
    currency VARCHAR(3) NOT NULL CHECK (length(currency) = 3),
    source VARCHAR(30) NOT NULL,
    observed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE price_observations
    ADD COLUMN IF NOT EXISTS product_url VARCHAR(2048);
UPDATE price_observations AS observations
SET product_url = watches.product_url
FROM product_watches AS watches
WHERE observations.watch_id = watches.id
  AND observations.product_url IS NULL;
ALTER TABLE price_observations
    ALTER COLUMN product_url SET NOT NULL;

CREATE INDEX IF NOT EXISTS ix_price_observations_watch_id
    ON price_observations(watch_id);
CREATE INDEX IF NOT EXISTS ix_price_observations_watch_observed
    ON price_observations(watch_id, observed_at);
