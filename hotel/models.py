from django.db import models
from django.contrib.auth.models import User

class CategorieChambre(models.Model):
    nom = models.CharField(max_length=100) # Ex: Suite de Luxe, Chambre Standard
    description = models.TextField()
    tarif_nuit = models.DecimalField(max_digits=10, decimal_places=2)
    capacite = models.IntegerField()

    def __str__(self):
        return self.nom

class Chambre(models.Model):
    numero = models.CharField(max_length=10, unique=True)
    categorie = models.ForeignKey(CategorieChambre, on_delete=models.CASCADE)
    disponible = models.BooleanField(default=True)
    image = models.ImageField(upload_to='chambres/', blank=True, null=True)

    def __str__(self):
        return f"Chambre {self.numero} ({self.categorie.nom})"

class ServiceAdditionnel(models.Model):
    nom = models.CharField(max_length=100) # Spa, Restaurant, Transfert aéroport
    prix = models.DecimalField(max_digits=8, decimal_places=2)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.nom

class Reservation(models.Model):
    STATUT_CHOICES = [
        ('confirmee', 'Confirmée'),
        ('check_in', 'Arrivé (Check-in)'),
        ('check_out', 'Parti (Check-out)'),
        ('annulee', 'Annulée'),
    ]

    client = models.ForeignKey(User, on_delete=models.CASCADE)
    chambre = models.ForeignKey(Chambre, on_delete=models.CASCADE)
    date_arrivee = models.DateField()
    date_depart = models.DateField()
    services = models.ManyToManyField(ServiceAdditionnel, blank=True)
    validee = models.BooleanField(default=False)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='confirmee')
    date_creation = models.DateTimeField(auto_now_add=True)

    def calculer_montant_total(self):
        # Calcul du nombre de nuits
        nb_nuits = (self.date_depart - self.date_arrivee).days
        if nb_nuits <= 0:
            nb_nuits = 1
        
        # Prix de la chambre pour la durée du séjour
        prix_chambre = nb_nuits * self.chambre.categorie.tarif_nuit
        
        # Ajout du prix des services additionnels sélectionnés
        prix_services = sum(service.prix for service in self.services.all())
        
        return prix_chambre + prix_services

    def __str__(self):
        return f"Réservation de {self.client.username} - Chambre {self.chambre.numero}"

class TachePersonnel(models.Model):
    ROLE_CHOICES = [
        ('receptionniste', 'Réceptionniste'),
        ('menage', 'Agent de ménage'),
    ]
    
    STATUT_CHOICES = [
        ('a_faire', 'À faire'),
        ('en_cours', 'En cours'),
        ('termine', 'Terminée'),
    ]

    titre = models.CharField(max_length=150)
    description = models.TextField()
    assigne_a = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'is_staff': True})
    role_concerne = models.CharField(max_length=30, choices=ROLE_CHOICES)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='a_faire')
    date_creation = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.titre} - {self.assigne_a.username}"

class ProfilClient(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profil_client')
    points_fidelite = models.IntegerField(default=0)

    def __str__(self):
        return f"Profil de {self.user.username} - {self.points_fidelite} points"

class PhotoGalerie(models.Model):
    CATEGORIES = [
        ('chambres', 'Chambres & Suites'),
        ('exterieur', 'Extérieur & Jardin'),
        ('restauration', 'Restauration & Bar'),
        ('evenements', 'Événements & Loisirs'),
    ]

    titre = models.CharField(max_length=150, verbose_name="Titre de la photo")
    image = models.ImageField(upload_to='galerie/', verbose_name="Fichier image")
    categorie = models.CharField(max_length=50, choices=CATEGORIES, default='chambres', verbose_name="Catégorie")
    description = models.TextField(blank=True, null=True, verbose_name="Description / Visite virtuelle")
    date_ajout = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.titre