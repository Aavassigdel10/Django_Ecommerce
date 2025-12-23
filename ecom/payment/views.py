from django.shortcuts import render, redirect
from django.contrib import messages
from cart.cart import Cart
from payment.forms import ShippingForm
from payment.models import ShippingAddress, Order, OrderItem, Transaction
from store.models import Product
from django_esewa import EsewaPayment
import uuid










def billing_info(request):
    cart = Cart(request)
    cart_products = cart.get_prods()
    quantities = cart.get_quants()
    totals = cart.cart_total()

    if not cart_products:
        messages.error(request, "Your cart is empty.")
        return redirect('cart_summary')

    if request.method == "POST":
        request.session['my_shipping'] = request.POST

    shipping_info = request.session.get('my_shipping', {})

    # Generate a unique transaction UUID
    transaction_uuid = str(uuid.uuid4())

    # Create transaction in DB
    Transaction.objects.create(
        transaction_uuid=transaction_uuid,
        transaction_amount=totals,
        transaction_status='pending',
        product=None
    )

    # Prepare fields for signature
    product_code = "EPAYTEST"
    total_amount = str(totals)
    secret_key = "8gBm/:&EnhH.1/q"
    message = f"{total_amount},{transaction_uuid},{product_code}"

    signature = generate_signature(secret_key, message)

    context = {
        'cart_products': cart_products,
        'quantities': quantities,
        'totals': totals,
        'shipping_info': shipping_info,
        'transaction_uuid': transaction_uuid,
        'product_code': product_code,
        'signature': signature,
    }

    return render(request, "payment/billing_info.html", context)







def checkout(request):
    cart = Cart(request)
    cart_products = cart.get_prods()
    quantities = cart.get_quants()
    totals = cart.cart_total()

    if request.user.is_authenticated:
        try:
            shipping_user = ShippingAddress.objects.get(user=request.user)
        except ShippingAddress.DoesNotExist:
            shipping_user = None
        shipping_form = ShippingForm(request.POST or None, instance=shipping_user)
    else:
        shipping_form = ShippingForm(request.POST or None)

    return render(
        request,
        "payment/checkout.html",
        {
            "cart_products": cart_products,
            "quantities": quantities,
            "totals": totals,
            "shipping_form": shipping_form,
        }
    )











def process_order(request):
    if request.method == "POST":
        cart = Cart(request)
        cart_products = cart.get_prods()
        quantities = cart.get_quants()
        totals = cart.cart_total()

        my_shipping = request.session.get('my_shipping', {})
        full_name = my_shipping.get('shipping_full_name', '')
        email = my_shipping.get('shipping_email', '')
        phone = my_shipping.get('shipping_phone', '')

        shipping_address = (
            f"{my_shipping.get('shipping_address1', '')}\n"
            f"{my_shipping.get('shipping_address2', '')}\n"
            f"{my_shipping.get('shipping_city', '')}"
        )

        user = request.user if request.user.is_authenticated else None

        # Create order
        create_order = Order(
            user=user,
            full_name=full_name,
            email=email,
            shipping_address=shipping_address,
            amount_paid=totals,
        )
        create_order.save()

        # Add order items
        for product in cart_products:
            price = product.sale_price if product.is_sale else product.price
            qty = quantities.get(str(product.id), 1)

            OrderItem.objects.create(
                order=create_order,
                product=product,
                user=user,
                quantity=qty,
                price=price,
            )

        messages.success(request, 'Order placed successfully!')
        cart.clear()  # Clear the cart after order
        return redirect('home')

    messages.error(request, "Access Denied")
    return redirect('home')


def payment_success(request, uid):
    try:
        transaction = Transaction.objects.get(transaction_uuid=uid)
        transaction.transaction_status = 'completed'
        transaction.save()
        messages.success(request, "Payment Successful!")
    except Transaction.DoesNotExist:
        messages.error(request, "Transaction not found.")
    return redirect('home')


def payment_failure(request, uid):
    try:
        transaction = Transaction.objects.get(transaction_uuid=uid)
        transaction.transaction_status = 'failed'
        transaction.save()
        messages.error(request, "Payment Failed. Please try again.")
    except Transaction.DoesNotExist:
        messages.error(request, "Transaction not found.")
    return redirect('cart_summary')
