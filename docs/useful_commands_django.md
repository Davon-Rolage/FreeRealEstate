### To run coverage report

```
docker-compose exec web python -m coverage run --source='.' manage.py run_tests --keepdb  
docker-compose exec web python -m coverage html
```

### To run tests in parallel

```
docker-compose exec web python manage.py run_tests --parallel 4 --keepdb
```

### To optimize images

```
docker-compose exec web python manage.py generate_cached_images --regenerate
```

### To cache images

```
docker-compose exec web python manage.py generate_cached_images
```

### To extract new translatable strings

```
docker-compose exec web python manage.py makemessages -l ru --ignore=node_modules --ignore=.git --ignore=venv --ignore=env --ignore=mobile/coverage --verbosity=2
```
