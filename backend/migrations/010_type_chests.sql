CREATE TABLE type_chests(code text PRIMARY KEY, label text NOT NULL, wax_ref text NOT NULL UNIQUE);
CREATE TABLE wood_type_frames(code text PRIMARY KEY, chest_code text NOT NULL REFERENCES type_chests(code),
    plate_marker text NOT NULL UNIQUE, locked_direction text NOT NULL CHECK(locked_direction IN ('unset','forward')));
