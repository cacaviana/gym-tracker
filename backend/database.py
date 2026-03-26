import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent / "gym_tracker.db"


def get_db() -> sqlite3.Connection:
    """Get a database connection with row_factory set to sqlite3.Row."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create tables and seed exercises if they don't exist."""
    conn = get_db()
    cursor = conn.cursor()

    # Create tables
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS exercises (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            muscle_group TEXT NOT NULL CHECK(muscle_group IN ('peito','costas','ombros','biceps','triceps','pernas','core')),
            equipment TEXT,
            location TEXT NOT NULL CHECK(location IN ('casa','academia','ambos')),
            description TEXT,
            image_url TEXT
        );

        CREATE TABLE IF NOT EXISTS workout_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            location TEXT NOT NULL CHECK(location IN ('casa','academia')),
            start_time TEXT NOT NULL,
            end_time TEXT,
            total_duration_minutes REAL,
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS session_exercises (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            exercise_id INTEGER NOT NULL,
            sets_completed INTEGER,
            reps INTEGER,
            weight_lbs REAL,
            rest_time_seconds INTEGER,
            form_rating INTEGER CHECK(form_rating BETWEEN 1 AND 5),
            notes TEXT,
            completed_at TEXT,
            FOREIGN KEY (session_id) REFERENCES workout_sessions(id) ON DELETE CASCADE,
            FOREIGN KEY (exercise_id) REFERENCES exercises(id)
        );

        CREATE TABLE IF NOT EXISTS ai_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER,
            role TEXT NOT NULL CHECK(role IN ('system','user','assistant')),
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES workout_sessions(id) ON DELETE SET NULL
        );
    """)

    # Check if exercises already seeded
    count = cursor.execute("SELECT COUNT(*) FROM exercises").fetchone()[0]
    if count == 0:
        _seed_exercises(cursor)

    conn.commit()
    conn.close()


def _make_slug(name: str) -> str:
    """Convert exercise name to URL-friendly slug."""
    import re
    slug = name.lower()
    # Replace accented characters
    replacements = {
        "á": "a", "à": "a", "ã": "a", "â": "a",
        "é": "e", "ê": "e",
        "í": "i",
        "ó": "o", "ô": "o", "õ": "o",
        "ú": "u", "ü": "u",
        "ç": "c",
    }
    for old, new in replacements.items():
        slug = slug.replace(old, new)
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")
    return slug


def _seed_exercises(cursor: sqlite3.Cursor):
    """Seed the exercises table with predefined exercises."""

    casa_exercises = [
        # Peito
        ("Supino reto com halteres", "peito", "Halteres + banco", "casa",
         "Deite no banco, halteres na altura do peito, empurre para cima."),
        ("Supino inclinado com halteres", "peito", "Halteres + banco inclinado", "casa",
         "Banco inclinado a 30-45 graus, halteres na altura do peito, empurre para cima."),
        ("Fly com halteres", "peito", "Halteres + banco", "casa",
         "Deite no banco, bracos abertos com halteres, junte na frente do peito."),
        # Costas
        ("Remada curvada com halteres", "costas", "Halteres", "casa",
         "Incline o tronco, puxe os halteres em direcao ao abdomen."),
        ("Remada unilateral com halteres", "costas", "Halteres + banco", "casa",
         "Apoie um joelho e mao no banco, puxe o halter com o braco livre."),
        # Ombros
        ("Desenvolvimento com halteres", "ombros", "Halteres", "casa",
         "Sentado ou em pe, empurre os halteres acima da cabeca."),
        ("Elevacao lateral", "ombros", "Halteres", "casa",
         "Em pe, levante os halteres lateralmente ate a altura dos ombros."),
        ("Elevacao frontal", "ombros", "Halteres", "casa",
         "Em pe, levante os halteres a frente ate a altura dos ombros."),
        # Biceps
        ("Rosca direta com halteres", "biceps", "Halteres", "casa",
         "Em pe, flexione os cotovelos trazendo os halteres ao ombro."),
        ("Rosca martelo", "biceps", "Halteres", "casa",
         "Em pe, pegada neutra, flexione os cotovelos."),
        ("Rosca concentrada", "biceps", "Halteres + banco", "casa",
         "Sentado, apoie o cotovelo na coxa interna, flexione o braco."),
        # Triceps
        ("Triceps frances com halteres", "triceps", "Halteres", "casa",
         "Sentado ou em pe, halter atras da cabeca, estenda os bracos."),
        ("Triceps kickback", "triceps", "Halteres", "casa",
         "Incline o tronco, estenda o braco para tras."),
        # Pernas
        ("Agachamento com halteres", "pernas", "Halteres", "casa",
         "Segure os halteres e agache ate as coxas ficarem paralelas."),
        ("Stiff com halteres", "pernas", "Halteres", "casa",
         "Em pe, desça os halteres mantendo as pernas semi-estendidas."),
        ("Afundo com halteres", "pernas", "Halteres", "casa",
         "De um passo a frente e flexione ambos os joelhos."),
        # Core
        ("Prancha", "core", "Peso corporal", "casa",
         "Apoie-se nos antebracos e pontas dos pes, mantenha o corpo reto."),
        ("Abdominal crunch", "core", "Peso corporal", "casa",
         "Deite de costas, joelhos flexionados, eleve o tronco."),
    ]

    academia_exercises = [
        # Peito
        ("Supino reto barra", "peito", "Barra + banco", "academia",
         "Deite no banco, barra na altura do peito, empurre para cima."),
        ("Crossover", "peito", "Cabo/polia", "academia",
         "Em pe entre as polias, puxe os cabos cruzando na frente do peito."),
        ("Peck deck", "peito", "Maquina peck deck", "academia",
         "Sentado na maquina, junte os bracos na frente do peito."),
        # Costas
        ("Puxada frontal", "costas", "Maquina/cabo", "academia",
         "Sentado, puxe a barra em direcao ao peito."),
        ("Remada baixa no cabo", "costas", "Cabo/polia", "academia",
         "Sentado, puxe o cabo em direcao ao abdomen."),
        ("Pulley costas", "costas", "Maquina pulley", "academia",
         "Sentado, puxe a barra por tras da cabeca ou na frente."),
        # Ombros
        ("Desenvolvimento na maquina", "ombros", "Maquina", "academia",
         "Sentado na maquina, empurre as alças para cima."),
        ("Elevacao lateral no cabo", "ombros", "Cabo/polia", "academia",
         "Em pe ao lado da polia, levante o cabo lateralmente."),
        # Biceps
        ("Rosca Scott", "biceps", "Banco Scott + barra/halter", "academia",
         "Apoie os bracos no banco Scott, flexione os cotovelos."),
        ("Rosca no cabo", "biceps", "Cabo/polia", "academia",
         "Em pe, puxe o cabo flexionando os cotovelos."),
        # Triceps
        ("Triceps pulley", "triceps", "Cabo/polia", "academia",
         "Em pe, empurre a barra/corda para baixo estendendo os cotovelos."),
        ("Mergulho em paralelas", "triceps", "Barras paralelas", "academia",
         "Apoie-se nas barras, desça flexionando os cotovelos."),
        # Pernas
        ("Leg press", "pernas", "Maquina leg press", "academia",
         "Sentado na maquina, empurre a plataforma com os pes."),
        ("Cadeira extensora", "pernas", "Maquina extensora", "academia",
         "Sentado, estenda as pernas contra a resistencia."),
        ("Mesa flexora", "pernas", "Maquina flexora", "academia",
         "Deitado, flexione as pernas contra a resistencia."),
        ("Panturrilha na maquina", "pernas", "Maquina", "academia",
         "Em pe ou sentado, eleve os calcanhares."),
        ("Hack squat", "pernas", "Maquina hack squat", "academia",
         "Apoie as costas na maquina e agache."),
        # Core
        ("Abdominal na maquina", "core", "Maquina abdominal", "academia",
         "Sentado na maquina, flexione o tronco contra a resistencia."),
        ("Prancha", "core", "Peso corporal", "academia",
         "Apoie-se nos antebracos e pontas dos pes, mantenha o corpo reto."),
    ]

    all_exercises = casa_exercises + academia_exercises

    for name, muscle_group, equipment, location, description in all_exercises:
        slug = _make_slug(name)
        image_url = f"/images/exercises/{slug}.svg"
        cursor.execute(
            """INSERT INTO exercises (name, muscle_group, equipment, location, description, image_url)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (name, muscle_group, equipment, location, description, image_url),
        )
