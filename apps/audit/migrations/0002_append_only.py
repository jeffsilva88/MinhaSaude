from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("audit", "0001_initial")]
    operations = [
        migrations.RunSQL(
            """
            CREATE FUNCTION prevent_audit_change() RETURNS trigger
            LANGUAGE plpgsql AS $$
            BEGIN
                RAISE EXCEPTION 'Audit events are append-only';
            END;
            $$;
            CREATE TRIGGER immutable_audit
            BEFORE UPDATE OR DELETE ON audit_auditlog
            FOR EACH ROW EXECUTE FUNCTION prevent_audit_change();
            """,
            """
            DROP TRIGGER immutable_audit ON audit_auditlog;
            DROP FUNCTION prevent_audit_change();
            """,
        )
    ]
