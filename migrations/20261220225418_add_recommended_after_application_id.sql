alter table applications add column recommended_after_application_id uuid references applications(id);
