# Hubl

Hubl is an open-source web interface for managing Docker containers and KVM virtual machines. Its goal is to centralize management without requiring you to move the Compose files already on your server.

## Docker

| Resource | Capabilities |
| --- | --- |
| Container | View status and logs. Depending on permissions, start, stop, or restart it. |
| Stack created in Hubl | Planned: create, view, and edit its Compose configuration. |
| External Compose stack | Planned: discover and link the original files without copying them into the database. |

## KVM

Hubl also has a section for managing KVM virtual machines. Setup instructions and a list of supported operations are still to be documented.

## Database

Hubl stores its internal data in a database, including user accounts, roles, permissions, audit events, bookmarks and application settings.

Permissions are stored in the `permissions` table. The setup wizard and Settings page manage database-backed configuration.

| Data | Storage location |
|---|---|
| User accounts, roles, permissions and audit events | Hubl database |
| Bookmarks and application settings | Hubl database |
| Application data | Docker volumes or host paths defined by each stack |

> Backing up the Hubl database does not replace backing up Docker volumes, bind mounts or the Compose files used by your services.

<!-- TODO: document the database engine, connection settings, schema, migration commands and backup/restore procedure -->

## Roadmap

The following features are planned for managing Docker Compose stacks that were created outside Hubl.

- Discover external Docker Compose stacks and link them to their original configuration files in read-only mode.
- Add editing for linked stacks, including validation, a change preview and conflict detection.
- Add an explicit deployment action, separate from saving configuration changes.
- Add support for generating a Compose draft from containers created with `docker run`, without automatically replacing the original container.