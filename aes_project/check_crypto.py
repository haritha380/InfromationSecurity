import importlib.util
print('yes' if importlib.util.find_spec('Crypto') else 'no')
