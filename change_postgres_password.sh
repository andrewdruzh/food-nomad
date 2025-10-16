#!/bin/bash

OLD_PW="$1"
NEW_PW="$2"
DATABASE_USER="fnadmin"
DB_SERVICE="db"
DATABASE_NAME="fn_prod"
CONFIG_FILE="docker-compose.dev.yml"

docker compose -f $CONFIG_FILE exec -ti $DB_SERVICE sh -c "POSTGRES_PASSWORD='$OLD_PW' psql -U $DATABASE_USER -d $DATABASE_NAME -c \"ALTER USER $DATABASE_USER WITH PASSWORD '$NEW_PW';\""
