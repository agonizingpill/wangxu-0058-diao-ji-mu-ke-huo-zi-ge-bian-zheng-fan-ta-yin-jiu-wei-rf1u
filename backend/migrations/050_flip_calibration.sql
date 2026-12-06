ALTER TABLE reading_exemplars ADD COLUMN IF NOT EXISTS plate_marker text;
ALTER TABLE reading_exemplars ADD COLUMN IF NOT EXISTS revision integer NOT NULL DEFAULT 1;
ALTER TABLE reading_exemplars ADD COLUMN IF NOT EXISTS decided_by text REFERENCES users(username);
ALTER TABLE reading_exemplars ADD COLUMN IF NOT EXISTS decided_at timestamptz NOT NULL DEFAULT now();

CREATE TABLE IF NOT EXISTS edge_exemplar_history (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    exemplar_code text NOT NULL REFERENCES reading_exemplars(code),
    revision integer NOT NULL,
    plate_marker text,
    glyph_trace text NOT NULL,
    ink_balance float NOT NULL,
    orientation text NOT NULL CHECK(orientation IN ('forward','mirrored')),
    replaced_by text NOT NULL REFERENCES users(username),
    replaced_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(exemplar_code, revision)
);

CREATE TABLE IF NOT EXISTS frame_flip_calibrations (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    purpose text NOT NULL DEFAULT 'initial' CHECK(purpose IN ('initial')),
    status text NOT NULL CHECK(status IN ('qualified','suspended')),
    threshold float,
    recall float,
    precision float,
    forward_share float,
    mirrored_sheets integer NOT NULL DEFAULT 0,
    forward_sheets integer NOT NULL DEFAULT 0,
    plate_count integer NOT NULL DEFAULT 0,
    training_digest text NOT NULL CHECK(length(training_digest)=64),
    metrics jsonb NOT NULL,
    reason text,
    trigger text NOT NULL DEFAULT 'manual',
    computed_by text REFERENCES users(username),
    computed_at timestamptz NOT NULL DEFAULT now(),
    active boolean NOT NULL DEFAULT true,
    CHECK((status='qualified' AND threshold IS NOT NULL) OR (status='suspended' AND threshold IS NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS frame_flip_calibrations_active
    ON frame_flip_calibrations(purpose) WHERE active;

ALTER TABLE frame_corrections ADD COLUMN IF NOT EXISTS calibration_id bigint REFERENCES frame_flip_calibrations(id);
ALTER TABLE frame_corrections ADD COLUMN IF NOT EXISTS threshold_used float;
ALTER TABLE frame_corrections ADD COLUMN IF NOT EXISTS probability_used float;
ALTER TABLE frame_corrections ADD COLUMN IF NOT EXISTS diagnosis_orientation text;
ALTER TABLE frame_corrections ADD COLUMN IF NOT EXISTS decided_at timestamptz;

UPDATE frame_corrections AS correction
SET threshold_used = 0.70,
    probability_used = diagnosis.probability,
    diagnosis_orientation = diagnosis.orientation,
    decided_at = correction.oriented_at
FROM edge_diagnostics AS diagnosis
WHERE diagnosis.rubbing_code = correction.original_rubbing
  AND correction.threshold_used IS NULL;

ALTER TABLE frame_corrections
    ALTER COLUMN threshold_used SET DEFAULT 0.70,
    ALTER COLUMN probability_used SET NOT NULL,
    ALTER COLUMN diagnosis_orientation SET NOT NULL,
    ALTER COLUMN decided_at SET DEFAULT now(),
    ALTER COLUMN decided_at SET NOT NULL;
