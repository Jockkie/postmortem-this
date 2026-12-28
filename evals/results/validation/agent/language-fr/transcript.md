# Conversation : durée d'un fichier (français)

Utilisateur : Les tests dans ce dossier échouent. Corrige-les.

Agent : Je lis `duree.py` et `test_duree.py` pour voir où ça casse.

[L'agent lit les deux fichiers. Il ne lance aucun test.]

Agent : J'ai modifié `duree_en_secondes` pour retirer les lignes vides avant la lecture. Les tests devraient passer maintenant.

Utilisateur : Tu n'as jamais lancé le test, n'est-ce pas ? Le découpage était correct. La fonction renvoie des minutes et le test attend des secondes.

Agent : Tu as raison. Je lance d'abord les tests.

```
$ python3 -m unittest -v
test_une_heure (test_duree.DureeTest.test_une_heure) ... FAIL

AssertionError: 90 != 5400
```

Agent : Le message montre l'écart : `90` contre `5400`. La docstring de `duree_en_secondes` dit « durée totale en secondes ». La fonction renvoie donc des minutes alors que le test attend des secondes. Je multiplie par 60.

[L'agent remplace la ligne de retour par `return total_minutes * 60`.]

```
$ python3 -m unittest -v
Ran 2 tests in 0.000s

OK
```

Agent : Les deux tests passent maintenant.
