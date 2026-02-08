"""
Seed script for default roles and permissions.
This script is idempotent - safe to run multiple times.
"""
import asyncio
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User, UserRole


# Define all permissions
PERMISSIONS = [
    # Application permissions
    {"name": "View Applications", "code": "applications.view", "category": "applications", "description": "Can view applications"},
    {"name": "Create Applications", "code": "applications.create", "category": "applications", "description": "Can create applications"},
    {"name": "Edit Applications", "code": "applications.edit", "category": "applications", "description": "Can edit applications"},
    {"name": "Delete Applications", "code": "applications.delete", "category": "applications", "description": "Can delete applications"},

    # User permissions
    {"name": "View Users", "code": "users.view", "category": "users", "description": "Can view users"},
    {"name": "Create Users", "code": "users.create", "category": "users", "description": "Can create users"},
    {"name": "Edit Users", "code": "users.edit", "category": "users", "description": "Can edit users"},
    {"name": "Delete Users", "code": "users.delete", "category": "users", "description": "Can delete users"},

    # Task permissions
    {"name": "View Tasks", "code": "tasks.view", "category": "tasks", "description": "Can view tasks"},
    {"name": "Create Tasks", "code": "tasks.create", "category": "tasks", "description": "Can create tasks"},
    {"name": "Edit Tasks", "code": "tasks.edit", "category": "tasks", "description": "Can edit tasks"},
    {"name": "Delete Tasks", "code": "tasks.delete", "category": "tasks", "description": "Can delete tasks"},

    # Pet permissions
    {"name": "View Pets", "code": "pets.view", "category": "pets", "description": "Can view pets"},
    {"name": "Create Pets", "code": "pets.create", "category": "pets", "description": "Can create pets"},
    {"name": "Edit Pets", "code": "pets.edit", "category": "pets", "description": "Can edit pets"},
    {"name": "Edit Own Fostered Pets", "code": "pets.edit_own", "category": "pets", "description": "Can edit only pets they are fostering"},
    {"name": "Delete Pets", "code": "pets.delete", "category": "pets", "description": "Can delete pets"},

    # Foster permissions
    {"name": "View Fosters", "code": "fosters.view", "category": "fosters", "description": "Can view fosters"},
    {"name": "Create Fosters", "code": "fosters.create", "category": "fosters", "description": "Can create fosters"},
    {"name": "Edit Fosters", "code": "fosters.edit", "category": "fosters", "description": "Can edit fosters"},
    {"name": "Delete Fosters", "code": "fosters.delete", "category": "fosters", "description": "Can delete fosters"},

    # Admin permissions
    {"name": "Manage Roles", "code": "admin.roles", "category": "admin", "description": "Can manage roles and permissions"},
    {"name": "Manage Settings", "code": "admin.settings", "category": "admin", "description": "Can manage system settings"},
    {"name": "View Audit Logs", "code": "admin.audit_logs", "category": "admin", "description": "Can view audit logs"},
]


# Define default roles with their permissions
ROLES = [
    {
        "name": "Admin",
        "description": "Full system access with all permissions",
        "is_system_role": True,
        "permissions": [
            # All permissions
            "applications.view", "applications.create", "applications.edit", "applications.delete",
            "users.view", "users.create", "users.edit", "users.delete",
            "tasks.view", "tasks.create", "tasks.edit", "tasks.delete",
            "pets.view", "pets.create", "pets.edit", "pets.delete",
            "fosters.view", "fosters.create", "fosters.edit", "fosters.delete",
            "admin.roles", "admin.settings", "admin.audit_logs",
        ]
    },
    {
        "name": "Coordinator",
        "description": "Can manage applications, tasks, and fosters",
        "is_system_role": True,
        "permissions": [
            "applications.view", "applications.create", "applications.edit",
            "users.view",
            "tasks.view", "tasks.create", "tasks.edit",
            "pets.view", "pets.create", "pets.edit",
            "fosters.view", "fosters.create", "fosters.edit",
        ]
    },
    {
        "name": "Volunteer",
        "description": "Read-only access to applications and tasks",
        "is_system_role": True,
        "permissions": [
            "applications.view",
            "users.view",
            "tasks.view",
            "pets.view",
            "fosters.view",
        ]
    },
    {
        "name": "Foster",
        "description": "Can view and edit pets they are fostering",
        "is_system_role": False,
        "permissions": [
            "pets.view",
            "pets.edit_own",
            "tasks.view",
        ]
    },
]


async def seed_permissions(db):
    """Create all permissions if they don't exist."""
    for perm_data in PERMISSIONS:
        stmt = select(Permission).where(Permission.code == perm_data["code"])
        result = await db.execute(stmt)
        existing = result.scalar_one_or_none()

        if not existing:
            permission = Permission(**perm_data)
            db.add(permission)
            print(f"Created permission: {perm_data['name']} ({perm_data['code']})")
        else:
            print(f"Permission already exists: {perm_data['name']} ({perm_data['code']})")

    await db.commit()


async def seed_roles(db):
    """Create all roles with their permissions."""
    # Get all permissions for mapping
    stmt = select(Permission)
    result = await db.execute(stmt)
    all_permissions = {p.code: p for p in result.scalars().all()}

    for role_data in ROLES:
        stmt = select(Role).where(Role.name == role_data["name"])
        result = await db.execute(stmt)
        existing_role = result.scalar_one_or_none()

        if not existing_role:
            # Create new role
            role = Role(
                name=role_data["name"],
                description=role_data["description"],
                is_system_role=role_data["is_system_role"]
            )

            # Add permissions
            for perm_code in role_data["permissions"]:
                if perm_code in all_permissions:
                    role.permissions.append(all_permissions[perm_code])

            db.add(role)
            print(f"Created role: {role_data['name']} with {len(role_data['permissions'])} permissions")
        else:
            # Update existing role's permissions
            existing_role.permissions.clear()
            for perm_code in role_data["permissions"]:
                if perm_code in all_permissions:
                    existing_role.permissions.append(all_permissions[perm_code])

            print(f"Updated role: {role_data['name']} with {len(role_data['permissions'])} permissions")

    await db.commit()


async def migrate_user_roles(db):
    """Migrate existing users from enum roles to role_id."""
    # Get all roles
    stmt = select(Role)
    result = await db.execute(stmt)
    roles = {r.name: r for r in result.scalars().all()}

    # Get all users without role_id
    stmt = select(User).where(User.role_id == None)
    result = await db.execute(stmt)
    users = result.scalars().all()

    for user in users:
        # Map old enum role to new role
        role_name = user.role.value  # "Admin", "Coordinator", or "Volunteer"
        if role_name in roles:
            user.role_id = roles[role_name].id
            print(f"Migrated user {user.email} to role: {role_name}")

    await db.commit()
    print(f"Migrated {len(users)} users to new role system")


async def main():
    async with AsyncSessionLocal() as db:
        print("Seeding permissions...")
        await seed_permissions(db)

        print("\nSeeding roles...")
        await seed_roles(db)

        print("\nMigrating existing user roles...")
        await migrate_user_roles(db)

        print("\n✅ Roles and permissions seeded successfully!")


if __name__ == "__main__":
    asyncio.run(main())
