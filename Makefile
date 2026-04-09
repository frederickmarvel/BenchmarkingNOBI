.PHONY: install db-init run docker-up docker-down test clean

# Install dependencies
install:
	pip install -r requirements.txt

# Initialize database
db-init:
	python scripts/init_db.py

# Run application locally
run:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Start Docker services
docker-up:
	docker-compose up -d
	@echo "Waiting for services to be ready..."
	@sleep 5
	@echo "Services started. Access API at http://localhost:8000/docs"

# Stop Docker services
docker-down:
	docker-compose down

# Rebuild Docker services
docker-rebuild:
	docker-compose down
	docker-compose build
	docker-compose up -d

# Initialize database in Docker
docker-db-init:
	docker-compose exec app python scripts/init_db.py

# View logs
logs:
	docker-compose logs -f

# Shell into app container
shell:
	docker-compose exec app bash

# Clean up
clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +

# Lint code
lint:
	python -m flake8 app/ --max-line-length=120

# Format code
format:
	python -m black app/

# Run tests
test:
	pytest tests/ -v
