CREATE TABLE chest_openings(code text PRIMARY KEY, chest_code text NOT NULL REFERENCES type_chests(code),
    wax_ref text NOT NULL, opening_slip text NOT NULL UNIQUE, requested_by text NOT NULL REFERENCES users(username),
    UNIQUE(chest_code,code));
CREATE TABLE opening_witnesses(opening_code text REFERENCES chest_openings(code), witness_role text CHECK(witness_role IN ('admin','operator')),
    witnessed_by text NOT NULL REFERENCES users(username), witness_ref text NOT NULL UNIQUE, witnessed_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(opening_code,witness_role),UNIQUE(opening_code,witnessed_by));
