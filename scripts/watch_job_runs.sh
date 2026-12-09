#!/usr/bin/env bash
set -euo pipefail

# Параметры подключения к PostgreSQL (как на хосте, т.к. порт 5432 опубликован)
export PGPASSWORD="${PGPASSWORD:-lab}"
PSQL="psql -h ${PGHOST:-localhost} -p ${PGPORT:-5432} -U ${PGUSER:-lab} -d ${PGDATABASE:-lab}"

echo "Наблюдение за job_runs в течение 120 секунд (опрос каждые 5 секунд)..."
end=$((SECONDS + 120))
while [ $SECONDS -lt $end ]; do
  echo "---- $(date '+%H:%M:%S') ----"
  $PSQL -c "SELECT slot, instance_id, started_at FROM job_runs ORDER BY slot DESC LIMIT 5;"
  sleep 5
done

echo
echo "Проверка: ровно одна запись на интервал должна быть в job_runs."
$PSQL -c "SELECT slot, count(*) FROM job_runs GROUP BY slot HAVING count(*) > 1;"
echo "(пустой результат выше = нарушений не найдено, задача выполнялась ровно один раз на интервал)"
