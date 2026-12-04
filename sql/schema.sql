-- Generated from learnmate.storage; review before applying to an existing database.


CREATE TABLE actions (
	id VARCHAR(64) NOT NULL, 
	kind VARCHAR(40) NOT NULL, 
	payload JSON NOT NULL, 
	status VARCHAR(24) NOT NULL, 
	result JSON, 
	created_at VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id)
)

;


CREATE TABLE documents (
	id VARCHAR(64) NOT NULL, 
	source VARCHAR(255) NOT NULL, 
	status VARCHAR(24) NOT NULL, 
	content_hash VARCHAR(64) NOT NULL, 
	path VARCHAR(255) NOT NULL, 
	error TEXT, 
	warnings JSON NOT NULL, 
	created_at VARCHAR(40) NOT NULL, 
	chunk_count INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (source)
)

;

CREATE INDEX ix_documents_status ON documents (status);


CREATE TABLE messages (
	id VARCHAR(64) NOT NULL, 
	session_id VARCHAR(64) NOT NULL, 
	`role` VARCHAR(20) NOT NULL, 
	content TEXT NOT NULL, 
	citations JSON NOT NULL, 
	created_at VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id)
)

;

CREATE INDEX ix_messages_session_id ON messages (session_id);

CREATE INDEX ix_message_session_time ON messages (session_id, created_at);


CREATE TABLE plans (
	id VARCHAR(64) NOT NULL, 
	topic VARCHAR(120) NOT NULL, 
	steps JSON NOT NULL, 
	daily_minutes INTEGER NOT NULL, 
	created_at VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id)
)

;


CREATE TABLE records (
	id VARCHAR(64) NOT NULL, 
	topic VARCHAR(120) NOT NULL, 
	minutes INTEGER NOT NULL, 
	created_at VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id)
)

;

CREATE INDEX ix_records_created_at ON records (created_at);


CREATE TABLE sessions (
	id VARCHAR(64) NOT NULL, 
	created_at VARCHAR(40) NOT NULL, 
	title VARCHAR(120) NOT NULL, 
	PRIMARY KEY (id)
)

;