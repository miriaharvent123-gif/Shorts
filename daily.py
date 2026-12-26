import random, engine, vault, ladder
total = random.randint(3,5)
vault.generate(1)
ladder.generate(1)
engine.generate(total-2)
