### To run coverage report

```
python -m coverage run --source='.' manage.py test --settings=FreeRealEstate.test_settings
python -m coverage html
```

### To optimize images

```
python manage.py generate_cached_images --regenerate
```