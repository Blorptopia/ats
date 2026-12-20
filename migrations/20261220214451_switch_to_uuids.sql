alter table companies rename column id to legacy_id;
alter table applications rename column company_id to legacy_company_id;
alter table companies add column id uuid not null unique default uuidv7();
alter table applications add column company_id uuid references companies(id);
update applications set company_id = (select id from companies where legacy_id = applications.legacy_company_id limit 1);
alter table applications alter column company_id set not null;
alter table applications drop column legacy_company_id;
alter table companies drop constraint companies_pkey;
alter table companies drop column legacy_id;
alter table companies add primary key (id);

alter table interviews drop constraint interviews_pkey;
alter table interviews drop column id;
alter table interviews add column id uuid primary key default uuidv7();

alter table applications rename column id to legacy_id;
alter table applications add column id uuid not null unique default uuidv7();
alter table interviews rename column application_id to legacy_application_id;
alter table interviews add column application_id uuid references applications(id);
update interviews set application_id = (select id from applications where legacy_id = interviews.legacy_application_id limit 1);
alter table interviews alter column application_id set not null;
alter table interviews drop column legacy_application_id;
alter table applications drop constraint applications_pkey;
alter table applications add primary key (id);
alter table applications drop column legacy_id;
