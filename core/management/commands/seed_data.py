"""
Seed demo data for PharmaManage
Usage: python manage.py seed_data
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import date, timedelta
import random


class Command(BaseCommand):
    help = 'Crée des données de démonstration pour PharmaManage'

    def handle(self, *args, **kwargs):
        from accounts.models import User
        from products.models import Category, Supplier, Product, ProductLot
        from orders.models import Order, OrderLine
        from sales.models import Sale, SaleLine

        self.stdout.write('🌱 Création des données de démonstration...')

        # --- Users ---
        admin, _ = User.objects.get_or_create(username='admin', defaults={
            'first_name': 'Admin', 'last_name': 'Principal', 'role': 'admin',
            'email': 'admin@pharma.cm', 'is_staff': True, 'is_superuser': True
        })
        admin.set_password('admin123')
        admin.save()

        caissier, _ = User.objects.get_or_create(username='caissier', defaults={
            'first_name': 'Marie', 'last_name': 'Dupont', 'role': 'cashier',
            'email': 'caissier@pharma.cm'
        })
        caissier.set_password('caissier123')
        caissier.save()

        gestionnaire, _ = User.objects.get_or_create(username='gestionnaire', defaults={
            'first_name': 'Jean', 'last_name': 'Kamga', 'role': 'stock_manager',
            'email': 'stock@pharma.cm'
        })
        gestionnaire.set_password('stock123')
        gestionnaire.save()

        self.stdout.write('  ✅ Utilisateurs créés')

        # --- Categories ---
        cat_names = ['Antibiotiques', 'Antidouleurs', 'Antipaludéens', 'Vitamines',
                     'Antidiabétiques', 'Antihypertenseurs', 'Antiseptiques', 'Dermatologie']
        categories = {}
        for name in cat_names:
            cat, _ = Category.objects.get_or_create(name=name)
            categories[name] = cat

        self.stdout.write('  ✅ Catégories créées')

        # --- Suppliers ---
        suppliers_data = [
            {'name': 'LABOREX Cameroun', 'contact': 'M. Ndongo', 'email': 'commandes@laborex.cm', 'phone': '+237 222 22 22 22'},
            {'name': 'UBIPHARM', 'contact': 'Mme Biya', 'email': 'ventes@ubipharm.cm', 'phone': '+237 233 33 33 33'},
            {'name': 'CAMEDIS', 'contact': 'M. Fochive', 'email': 'info@camedis.cm', 'phone': '+237 244 44 44 44'},
        ]
        suppliers = []
        for s in suppliers_data:
            sup, _ = Supplier.objects.get_or_create(name=s['name'], defaults=s)
            suppliers.append(sup)

        self.stdout.write('  ✅ Fournisseurs créés')

        # --- Products ---
        products_data = [
            {'name': 'Amoxicilline 500mg', 'category': 'Antibiotiques', 'price': 1500, 'barcode': 'AMX500'},
            {'name': 'Paracétamol 1000mg', 'category': 'Antidouleurs', 'price': 500, 'barcode': 'PAR1000'},
            {'name': 'Artémether-Luméfantrine', 'category': 'Antipaludéens', 'price': 3500, 'barcode': 'ARTLUM'},
            {'name': 'Vitamine C 500mg', 'category': 'Vitamines', 'price': 750, 'barcode': 'VITC500'},
            {'name': 'Metformine 500mg', 'category': 'Antidiabétiques', 'price': 2000, 'barcode': 'MET500'},
            {'name': 'Amlodipine 5mg', 'category': 'Antihypertenseurs', 'price': 1800, 'barcode': 'AML5'},
            {'name': 'Ibuprofen 400mg', 'category': 'Antidouleurs', 'price': 600, 'barcode': 'IBU400'},
            {'name': 'Chloroquine 100mg', 'category': 'Antipaludéens', 'price': 1200, 'barcode': 'CHL100'},
            {'name': 'Betadine solution', 'category': 'Antiseptiques', 'price': 2500, 'barcode': 'BETA125'},
            {'name': 'Ciprofloxacine 500mg', 'category': 'Antibiotiques', 'price': 2200, 'barcode': 'CIP500'},
            {'name': 'Vitamine B Complex', 'category': 'Vitamines', 'price': 1100, 'barcode': 'VITBC'},
            {'name': 'Metronidazole 500mg', 'category': 'Antibiotiques', 'price': 900, 'barcode': 'MET500B'},
            {'name': 'Crème Hydrocortisone', 'category': 'Dermatologie', 'price': 1800, 'barcode': 'HYD1'},
            {'name': 'Doxycycline 100mg', 'category': 'Antibiotiques', 'price': 1600, 'barcode': 'DOX100'},
            {'name': 'Salbutamol inhalateur', 'category': 'Antidouleurs', 'price': 4500, 'barcode': 'SAL200'},
        ]

        products = []
        today = date.today()
        for pd in products_data:
            prod, created = Product.objects.get_or_create(
                barcode=pd['barcode'],
                defaults={
                    'name': pd['name'],
                    'category': categories[pd['category']],
                    'price': pd['price'],
                    'supplier': random.choice(suppliers),
                }
            )
            products.append(prod)

            if created or not prod.lots.exists():
                # Normal lot
                ProductLot.objects.create(
                    product=prod,
                    quantity=random.randint(20, 150),
                    expiration_date=today + timedelta(days=random.randint(180, 730)),
                    batch_number=f'LOT-{prod.pk}-A'
                )
                # Some products with critical/expired lots for demo
                if random.random() < 0.3:
                    ProductLot.objects.create(
                        product=prod,
                        quantity=random.randint(2, 8),
                        expiration_date=today + timedelta(days=random.randint(5, 25)),
                        batch_number=f'LOT-{prod.pk}-NEAR'
                    )
                if random.random() < 0.15:
                    ProductLot.objects.create(
                        product=prod,
                        quantity=random.randint(1, 5),
                        expiration_date=today - timedelta(days=random.randint(5, 60)),
                        batch_number=f'LOT-{prod.pk}-EXP'
                    )

        self.stdout.write('  ✅ Produits et lots créés')

        # --- Orders ---
        if Order.objects.count() == 0:
            for i in range(5):
                order = Order.objects.create(
                    supplier=random.choice(suppliers),
                    status=random.choice(['pending', 'validated', 'delivered', 'pending']),
                    notes='Commande de réapprovisionnement',
                )
                selected = random.sample(products, random.randint(2, 5))
                for prod in selected:
                    line = OrderLine.objects.create(
                        order=order,
                        product=prod,
                        quantity=random.randint(10, 50),
                        price=prod.price * 0.7,  # purchase price ~70% of retail
                    )
                order.recalculate_total()
            self.stdout.write('  ✅ Commandes créées')

        # --- Sales ---
        if Sale.objects.count() == 0:
            users_list = [admin, caissier]
            for i in range(20):
                sale = Sale.objects.create(user=random.choice(users_list))
                selected = random.sample(products[:10], random.randint(1, 4))
                for prod in selected:
                    qty = random.randint(1, 3)
                    SaleLine.objects.create(
                        sale=sale,
                        product=prod,
                        quantity=qty,
                        price=prod.price,
                    )
                sale.recalculate_total()
            self.stdout.write('  ✅ Ventes créées')

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('✨ Données de démonstration créées avec succès !'))
        self.stdout.write('')
        self.stdout.write('🔐 Comptes de connexion :')
        self.stdout.write('   Admin       : admin / admin123')
        self.stdout.write('   Caissier    : caissier / caissier123')
        self.stdout.write('   Gestionnaire: gestionnaire / stock123')
        self.stdout.write('')
