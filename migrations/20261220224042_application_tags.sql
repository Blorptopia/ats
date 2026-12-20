create table application_tags (
	id uuid primary key default uuidv7(),
	name text not null
);
create table application_to_tags (
	application_id uuid not null references applications(id),
	tag_id uuid not null references application_tags(id),

	primary key (application_id, tag_id)
);
