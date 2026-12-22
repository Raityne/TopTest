CREATE TABLE IF NOT EXISTS images (
 id serial PRIMARY KEY, cdn_url text NOT NULL, content bytea NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
 id serial PRIMARY KEY, username varchar(20) UNIQUE NOT NULL,
 first_name varchar(20) NOT NULL, last_name varchar(20) NOT NULL,
 phone varchar(12) UNIQUE NOT NULL, birth_day date NOT NULL,
 password_hash text NOT NULL, status varchar(10) NOT NULL DEFAULT 'active',
 avatar_id integer REFERENCES images
);
CREATE TABLE IF NOT EXISTS user_roles (
 user_id integer REFERENCES users ON DELETE CASCADE,
 role varchar(32) DEFAULT 'R_USER', PRIMARY KEY(user_id,role)
);
CREATE TABLE IF NOT EXISTS sessions (
 token_hash text PRIMARY KEY, user_id integer NOT NULL REFERENCES users ON DELETE CASCADE,
 expires_at timestamptz NOT NULL
);
CREATE TABLE IF NOT EXISTS posts (
 id serial PRIMARY KEY, author_id integer NOT NULL REFERENCES users,
 title varchar(40) NOT NULL, description varchar(100) NOT NULL,
 content varchar(1000) NOT NULL, main_image_id integer REFERENCES images,
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS feed_order ON posts(created_at DESC,id DESC);
