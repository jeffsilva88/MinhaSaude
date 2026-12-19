# Modelo lógico PostgreSQL
Convenções: PK BigAutoField; FK profile indexada; timestamps created_at/updated_at; Decimal para valores; unidade explícita; campos opcionais NULL. FK clínica PROTECT no fluxo comum; exclusão legal por serviço dedicado. Índices (profile, measured_at), (profile, date), metas por vigência. Migrações testadas em PostgreSQL real.

| Entidade | Campos principais além de id/timestamps |
|---|---|
| CustomUser | username, email únicos normalizados, full_name, password hash, role, is_active, last_login |
| HealthProfile | user 1:1, birth_date, height_cm, initial_weight_kg, health_goals, timezone; meta inicial em WeightGoal |
| ProfessionalGrant | professional, profile, scopes, status, granted_at, expires_at, revoked_at |
| DeletionRequest | user, status, requested_at, resolved_at |
| AuditLog | actor, profile, entity, object_id, operation, protected_before, protected_after, reason, occurred_at |
| WeightRecord | profile, weight_kg, measured_at, condition |
| BodyMeasurement | profile, measured_at, abdominal/waist/hip/arm/chest/thigh_cm |
| BodyComposition | profile, measured_at, body_fat_pct, lean_mass_kg, visceral_fat, visceral_unit, muscle_mass_kg, water_pct, method, device |
| WeightGoal | profile, type, starting_weight, target_weight, start_date, target_date nullable, status, completed_at |
| WeighingSchedule | profile 1:1, target_days_per_week, active |
| GlucoseHealthProfile | profile 1:1, diabetes_type, diagnosis_date, uses_insulin, clinical_context |
| GlucoseRecord | profile, glucose_value, measured_at, measurement_date, condition, source, fasting_hours, meal FK nullable, symptoms M:N |
| GlucoseTarget | profile, condition, lower_limit, upper_limit, professional, reference_source, effective_from/until |
| BloodPressureHealthProfile | profile 1:1, clinical_condition, diagnosis_date, uses_medication, clinical_context |
| BloodPressureRecord | profile, systolic, diastolic, heart_rate, measured_at, measurement_date, period, condition, arm, position, source, symptoms M:N |
| BloodPressureTarget | profile, context, systolic_min/max, diastolic_min/max, professional, reference_source, effective_from/until |
| Symptom | code unique, name, active, applicable_domains |
| FoodCategory / Nutrient | code, name; nutrient unit |
| Food | owner nullable (shared), category, name, preparation, source, source_version, base_unit, moderation_status |
| FoodNutrient | food, nutrient, amount_per_100 nullable; unique pair |
| FoodPortion | food, label, base_quantity, base_unit |
| MealRecord | profile, meal_type, consumed_at, hunger/satiety nullable, private_photo nullable |
| MealItem | meal, food, quantity, unit, base_quantity, nutrient_snapshot, source_version |
| Recipe / RecipeIngredient | owner, name, yield_quantity/unit; recipe, food, quantity/unit |
| MealPlan / MealPlanItem | profile, period, planned_at, recipe/food, quantity |
| NutritionGoal | profile, nutrient, lower/upper, unit, effective_from/until, professional nullable |
| DietaryRestriction / FoodAllergy / FoodPreference | profile, description or food FK |
| HydrationRecord | profile, volume_ml, consumed_at |
| ActivityRecord | profile, type, started_at, duration_min, distance_km, intensity, energy_kcal, energy_source |
| SleepRecord | profile, started_at, ended_at, quality, awakenings, nap, notes |
| MedicationSchedule | profile, name, dose, dose_unit, purpose, start/end, schedule |
| MedicationRecord | profile, schedule nullable, medication_name, dose, dose_unit, scheduled_at, administered_at, status |
| ExamRecord | profile, exam_type, numeric_result or text_result, unit, collected_at, laboratory, reference_text, method |
| ExamAttachment | exam, private_path, mime, size, checksum |
| Goal | profile, domain, metric, target, unit, effective_from/until, status |
| Notification | profile, type, severity, source_object, rule_version, created_at, read_at, dedup_key |

HbA1cRecord pode ser implementado como tipo de ExamRecord (evitar duplicação). Metas especializadas são fonte oficial; Goal somente para domínios sem entidade própria. Auditoria clínica protegida separadamente de logs administrativos. Restrições: valores positivos quando aplicável, percentuais 0–100, início antes do fim, limites ordenados, unicidade de nutrientes e autorização ativa; validações entre tabelas em serviço transacional. Limites diários e exclusão de vigências sobrepostas dependem das decisões clínicas. Não criar dados clínicos de exemplo em produção.
