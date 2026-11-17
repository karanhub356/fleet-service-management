# Fleet Service Management System

A small Python CLI demo of core OOP and SQL fundamentals, built as portfolio
evidence for an AI & Data Science role.

## What it shows

- **OOP** -- abstract base class `Vehicle`, with `Car` / `Truck` subclasses
  whose service intervals genuinely differ; encapsulated odometer updates
  (mileage can never go backwards); polymorphism via a shared `Notifiable`
  interface over a mixed list of objects.
- **Design patterns** -- Strategy pattern for pluggable service-tier pricing
  (`StandardService` vs `PremiumService`); composition over inheritance for
  `ServiceRecord` history.
- **SQL** -- normalized SQLite schema (`vehicles`, `technicians`,
  `service_records`) with CTE queries for overdue vehicles and technician
  workload, including the fan-out join gotcha kept separate on purpose.

## Run it

python main.py

No dependencies beyond the standard library; SQLite is built in.

## Layout

- models.py -- domain models + strategy pattern
- database.py -- SQLite persistence + the two analytical queries
- main.py -- demo entry point
