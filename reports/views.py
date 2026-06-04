from calendar import month_name
from datetime import date

from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from users.permissions import IsStaffUser
from rest_framework.response import Response
from rest_framework.views import APIView

from advertising.models import AdCampaign
from customers.models import Customer
from financing.models import LoanApplication, Payment
from inventory.models import Motorbike
from marketing.models import Promotion, SMSCampaign
from sales.models import Lead, Sale
from service.models import ServiceRecord
from shop.models import Order


def zero_if_none(value):
    return value or 0


def month_start(year, month):
    return date(year, month, 1)


def add_months(value, months):
    month = value.month - 1 + months
    year = value.year + month // 12
    month = month % 12 + 1
    return date(year, month, 1)


class DashboardSummaryView(APIView):
    """GET /api/reports/dashboard/ - return high-level CRM totals."""

    permission_classes = [IsAuthenticated, IsStaffUser]

    def get(self, request):
        today = timezone.localdate()
        month_start_date = today.replace(day=1)
        next_month_start = add_months(month_start_date, 1)
        sales_this_month = Sale.objects.filter(
            created_at__date__gte=month_start_date,
            created_at__date__lt=next_month_start,
        )
        paid_online_orders = Order.objects.filter(status__in=['paid', 'paid_demo'])
        pending_online_orders = Order.objects.filter(status__in=['pending', 'confirmed'])
        recent_online_orders = [
            {
                'id': order.id,
                'customer_order_number': order.customer_order_number,
                'customer_name': order.crm_customer.full_name,
                'bike': str(order.motorbike),
                'amount': order.total_amount,
                'status': order.status,
                'created_at': order.created_at,
            }
            for order in Order.objects.select_related('crm_customer', 'motorbike', 'motorbike__model').order_by('-created_at')[:10]
        ]

        data = {
            'total_customers': Customer.objects.count(),
            'total_bikes_in_stock': Motorbike.objects.filter(status='available').count(),
            'total_bikes_sold': Motorbike.objects.filter(status='sold').count(),
            'total_sales_this_month': sales_this_month.count(),
            'revenue_this_month': zero_if_none(sales_this_month.aggregate(total=Sum('sale_price'))['total']),
            'active_loans': LoanApplication.objects.filter(status='active').count(),
            'pending_services': ServiceRecord.objects.exclude(status__in=['completed', 'delivered']).count(),
            'active_campaigns': AdCampaign.objects.filter(status='active').count(),
            'total_leads': Lead.objects.count(),
            'leads_closed_won': Lead.objects.filter(stage='closed_won').count(),
            'online_orders_count': Order.objects.count(),
            'pending_orders_count': pending_online_orders.count(),
            'revenue_from_online_orders': zero_if_none(paid_online_orders.aggregate(total=Sum('total_amount'))['total']),
            'recent_online_orders': recent_online_orders,
        }
        return Response(data)


class SalesReportView(APIView):
    """GET /api/reports/sales/ - return monthly sales, payment, salesperson, and recent sales data."""

    permission_classes = [IsAuthenticated, IsStaffUser]

    def get(self, request):
        today = timezone.localdate()
        year = int(request.query_params.get('year', today.year))
        month = int(request.query_params.get('month', today.month))
        selected_month = month_start(year, month)
        first_month = add_months(selected_month, -11)

        monthly_sales = []
        for offset in range(12):
            current = add_months(first_month, offset)
            next_month = add_months(current, 1)
            sales = Sale.objects.filter(sale_date__gte=current, sale_date__lt=next_month)
            monthly_sales.append({
                'month': month_name[current.month],
                'year': current.year,
                'total_sales': sales.count(),
                'total_revenue': zero_if_none(sales.aggregate(total=Sum('sale_price'))['total']),
            })

        sales_by_payment_method = list(
            Sale.objects.values('payment_method')
            .annotate(count=Count('id'))
            .order_by('payment_method')
        )
        sales_by_salesperson_raw = list(
            Sale.objects.values(
                'salesperson_id',
                'salesperson__first_name',
                'salesperson__last_name',
                'salesperson__username',
            )
            .annotate(total_sales=Count('id'), total_revenue=Sum('sale_price'))
            .order_by('-total_sales')
        )
        sales_by_salesperson = []
        for item in sales_by_salesperson_raw:
            full_name = f"{item['salesperson__first_name'] or ''} {item['salesperson__last_name'] or ''}".strip()
            sales_by_salesperson.append({
                'name': full_name or item['salesperson__username'] or 'Online sales',
                'total_sales': item['total_sales'],
                'total_revenue': zero_if_none(item['total_revenue']),
            })

        recent_sales = [
            {
                'customer_name': sale.customer.full_name,
                'motorbike': str(sale.motorbike),
                'sale_price': sale.sale_price,
                'salesperson_name': sale.salesperson.get_full_name() if sale.salesperson else 'Online sales',
                'sale_date': sale.sale_date,
            }
            for sale in Sale.objects.select_related('customer', 'motorbike', 'motorbike__model', 'salesperson').order_by('-created_at')[:10]
        ]

        return Response({
            'monthly_sales': monthly_sales,
            'sales_by_payment_method': sales_by_payment_method,
            'sales_by_salesperson': sales_by_salesperson,
            'recent_sales': recent_sales,
        })


class InventoryReportView(APIView):
    """GET /api/reports/inventory/ - return stock, brand, selling model, and low-stock data."""

    permission_classes = [IsAuthenticated, IsStaffUser]

    def get(self, request):
        stock_summary = list(
            Motorbike.objects.values('status')
            .annotate(count=Count('id'))
            .order_by('status')
        )
        stock_by_brand = [
            {'brand': item['model__brand'], 'count': item['count']}
            for item in Motorbike.objects.values('model__brand')
            .annotate(count=Count('id'))
            .order_by('model__brand')
        ]
        top_selling_models = [
            {
                'brand': item['motorbike__model__brand'],
                'model_name': item['motorbike__model__model_name'],
                'total_sold': item['total_sold'],
            }
            for item in Sale.objects.values('motorbike__model__brand', 'motorbike__model__model_name')
            .annotate(total_sold=Count('id'))
            .order_by('-total_sold')[:5]
        ]
        low_stock_alert = [
            {
                'brand': item['model__brand'],
                'model_name': item['model__model_name'],
                'available_count': item['available_count'],
            }
            for item in Motorbike.objects.filter(status='available')
            .values('model_id', 'model__brand', 'model__model_name')
            .annotate(available_count=Count('id'))
            .filter(available_count__lt=3)
            .order_by('available_count')
        ]

        return Response({
            'stock_summary': stock_summary,
            'stock_by_brand': stock_by_brand,
            'top_selling_models': top_selling_models,
            'low_stock_alert': low_stock_alert,
        })


class FinancingReportView(APIView):
    """GET /api/reports/financing/ - return loan, collection, pending, and defaulter data."""

    permission_classes = [IsAuthenticated, IsStaffUser]

    def get(self, request):
        today = timezone.localdate()
        first_month = add_months(today.replace(day=1), -5)
        loans_summary = list(
            LoanApplication.objects.values('status')
            .annotate(count=Count('id'))
            .order_by('status')
        )
        total_loan_amount = zero_if_none(LoanApplication.objects.aggregate(total=Sum('loan_amount'))['total'])
        total_collected = zero_if_none(Payment.objects.filter(status='confirmed').aggregate(total=Sum('amount'))['total'])

        defaulters = [
            {
                'customer_name': loan.customer.full_name,
                'customer_phone': loan.customer.phone,
                'loan_amount': loan.loan_amount,
                'status': loan.status,
            }
            for loan in LoanApplication.objects.select_related('customer').filter(status='defaulted')
        ]

        monthly_collections = []
        for offset in range(6):
            current = add_months(first_month, offset)
            next_month = add_months(current, 1)
            payments = Payment.objects.filter(
                status='confirmed',
                payment_date__date__gte=current,
                payment_date__date__lt=next_month,
            )
            monthly_collections.append({
                'month': month_name[current.month],
                'year': current.year,
                'total_amount': zero_if_none(payments.aggregate(total=Sum('amount'))['total']),
            })

        return Response({
            'loans_summary': loans_summary,
            'total_loan_amount': total_loan_amount,
            'total_collected': total_collected,
            'total_pending': total_loan_amount - total_collected,
            'defaulters': defaulters,
            'monthly_collections': monthly_collections,
        })


class AdvertisingReportView(APIView):
    """GET /api/reports/advertising/ - return campaign budget, spend, lead, and platform data."""

    permission_classes = [IsAuthenticated, IsStaffUser]

    def get(self, request):
        campaigns_summary = list(
            AdCampaign.objects.values('status')
            .annotate(count=Count('id'))
            .order_by('status')
        )
        campaigns_by_platform = list(
            AdCampaign.objects.values('platform')
            .annotate(count=Count('id'), total_budget=Sum('budget'))
            .order_by('platform')
        )
        totals = AdCampaign.objects.aggregate(
            total_budget=Sum('budget'),
            total_spent=Sum('amount_spent'),
            total_leads_generated=Sum('leads_generated'),
        )
        total_budget = zero_if_none(totals['total_budget'])
        total_spent = zero_if_none(totals['total_spent'])
        total_leads_generated = zero_if_none(totals['total_leads_generated'])
        overall_cost_per_lead = 0 if total_leads_generated == 0 else total_spent / total_leads_generated

        top_campaigns = [
            {
                'title': campaign.title,
                'platform': campaign.platform,
                'budget': campaign.budget,
                'amount_spent': campaign.amount_spent,
                'leads_generated': campaign.leads_generated,
                'cost_per_lead': campaign.cost_per_lead,
            }
            for campaign in AdCampaign.objects.order_by('-leads_generated')[:5]
        ]

        return Response({
            'campaigns_summary': campaigns_summary,
            'campaigns_by_platform': campaigns_by_platform,
            'total_budget': total_budget,
            'total_spent': total_spent,
            'total_leads_generated': total_leads_generated,
            'overall_cost_per_lead': overall_cost_per_lead,
            'top_campaigns': top_campaigns,
        })


class MarketingReportView(APIView):
    """GET /api/reports/marketing/ - return SMS campaign and promotion report data."""

    permission_classes = [IsAuthenticated, IsStaffUser]

    def get(self, request):
        sms_summary = list(
            SMSCampaign.objects.values('status')
            .annotate(count=Count('id'))
            .order_by('status')
        )
        total_sms_sent = zero_if_none(SMSCampaign.objects.aggregate(total=Sum('total_sent'))['total'])

        def promotion_item(promotion):
            return {
                'title': promotion.title,
                'discount_percentage': promotion.discount_percentage,
                'discount_amount': promotion.discount_amount,
                'start_date': promotion.start_date,
                'end_date': promotion.end_date,
            }

        active_promotions = [
            promotion_item(promotion)
            for promotion in Promotion.objects.filter(status='active').order_by('start_date')
        ]
        upcoming_promotions = [
            promotion_item(promotion)
            for promotion in Promotion.objects.filter(status='upcoming').order_by('start_date')
        ]
        recent_sms_campaigns = list(
            SMSCampaign.objects.order_by('-created_at')
            .values('title', 'status', 'total_sent', 'sent_at')[:5]
        )

        return Response({
            'sms_summary': sms_summary,
            'total_sms_sent': total_sms_sent,
            'active_promotions': active_promotions,
            'upcoming_promotions': upcoming_promotions,
            'recent_sms_campaigns': recent_sms_campaigns,
        })
