CREATE TABLE reading_exemplars(code text PRIMARY KEY, glyph_trace text NOT NULL, ink_balance float NOT NULL,
    orientation text NOT NULL CHECK(orientation IN ('forward','mirrored')));
CREATE TABLE edge_rubbings(code text PRIMARY KEY, frame_code text NOT NULL REFERENCES wood_type_frames(code),
    plate_marker text NOT NULL, glyph_trace text NOT NULL, ink_balance float NOT NULL, sheet_ref text NOT NULL UNIQUE,
    captured_by text NOT NULL REFERENCES users(username), created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(frame_code,code));
CREATE TABLE edge_diagnostics(rubbing_code text PRIMARY KEY REFERENCES edge_rubbings(code), orientation text NOT NULL,
    probability float NOT NULL CHECK(probability BETWEEN 0 AND 1), training_digest text NOT NULL CHECK(length(training_digest)=64),
    scores jsonb NOT NULL);
