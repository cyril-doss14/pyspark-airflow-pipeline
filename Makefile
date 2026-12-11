.PHONY: setup run test airflow
MONTH ?= 2024-01
setup:
	python -m pip install -r requirements.txt
run:
	python -m src.download --month $(MONTH)
	python -m src.transform --month $(MONTH)
	python -m src.quality --month $(MONTH)
	python -m src.report --month $(MONTH)
test:
	python -m pytest -q
airflow:  # local Airflow with this DAG folder
	pip install "apache-airflow==2.10.*" --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-3.11.txt"
	AIRFLOW_HOME=$(CURDIR)/airflow AIRFLOW__CORE__DAGS_FOLDER=$(CURDIR)/dags AIRFLOW__CORE__LOAD_EXAMPLES=False TAXI_PROJECT_DIR=$(CURDIR) airflow standalone
