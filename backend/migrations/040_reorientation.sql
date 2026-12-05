CREATE TABLE frame_corrections(code text PRIMARY KEY, frame_code text NOT NULL UNIQUE REFERENCES wood_type_frames(code),
    opening_code text NOT NULL REFERENCES chest_openings(code), original_rubbing text NOT NULL REFERENCES edge_rubbings(code),
    confirmed_rubbing text UNIQUE REFERENCES edge_rubbings(code), alignment_ref text NOT NULL UNIQUE,
    oriented_by text NOT NULL REFERENCES users(username), oriented_at timestamptz NOT NULL DEFAULT now(),
    accepted_by text REFERENCES users(username), accepted_at timestamptz);
