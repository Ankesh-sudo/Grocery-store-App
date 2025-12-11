document.addEventListener('DOMContentLoaded', () => {
    const itemList = document.getElementById('item-list');
    const categoryChipsContainer = document.getElementById('category-chips'); 
    const searchBar = document.getElementById('search-bar');
    const cartItemsList = document.getElementById('cart-items');
    const cartTotalEl = document.getElementById('cart-total');
    const checkoutBtn = document.getElementById('checkout-btn');
    
    // --- NEW: Auth Elements ---
    const welcomeMessage = document.getElementById('welcome-message');
    const logoutLink = document.getElementById('logout-link');
    
    let inventory = [];
    let cart = []; 
    let currentUser = null; // <-- NEW: Store user data

    // ---
    // NEW: Check Login State Function
    // ---
    function checkLoginState() {
        const userData = sessionStorage.getItem('groceryUser');
        if (userData) {
            currentUser = JSON.parse(userData);
            welcomeMessage.innerHTML = `Welcome, <strong>${currentUser.name}!</strong>`;
            logoutLink.style.display = 'block';
        } else {
            welcomeMessage.innerHTML = 'Welcome, Guest! <a href="/login">Login/Sign Up</a>';
            logoutLink.style.display = 'none';
        }
    }

    // --- Core Functions ---

    async function fetchInventory() {
        try {
            const response = await fetch('/api/inventory');
            inventory = await response.json();
            renderItems(inventory);
            populateCategories(inventory);
        } catch (error) {
            console.error('Error fetching inventory:', error);
            itemList.innerHTML = '<p class="message error">Error loading items. Please try again later.</p>';
        }
    }

    function renderItems(items) {
        // (Function unchanged)
        itemList.innerHTML = '';
        if (items.length === 0) { itemList.innerHTML = '<p>No items found.</p>'; return; }
        items.forEach(item => {
            const itemCard = document.createElement('div');
            itemCard.className = 'item-card';
            const imageUrl = item.image_url || '/images/placeholder.png';
            itemCard.innerHTML = `
                <img src="${imageUrl}" alt="${item.name}">
                <h3>${item.name}</h3>
                <p class="category">${item.category}</p>
                <p class="stock">In Stock: ${item.quantity}</p>
                <div class="card-footer">
                    <span class="price">₹${item.price.toFixed(2)}</span>
                    <button class="add-to-cart-btn" data-id="${item.id}">+</button>
                </div>`;
            itemCard.querySelector('.add-to-cart-btn').addEventListener('click', () => {
                addToCart(item.id);
            });
            itemList.appendChild(itemCard);
        });
    }

    function populateCategories(items) {
        // (Function unchanged)
        const categories = [...new Set(items.map(item => item.category))];
        categoryChipsContainer.innerHTML = ''; 
        const allChip = document.createElement('button');
        allChip.className = 'category-chip active';
        allChip.textContent = 'All';
        allChip.dataset.category = '';
        allChip.addEventListener('click', () => handleCategoryClick(allChip));
        categoryChipsContainer.appendChild(allChip);
        categories.sort().forEach(category => {
            const chip = document.createElement('button');
            chip.className = 'category-chip';
            chip.textContent = category;
            chip.dataset.category = category;
            chip.addEventListener('click', () => handleCategoryClick(chip));
            categoryChipsContainer.appendChild(chip);
        });
    }

    function handleCategoryClick(clickedChip) {
        // (Function unchanged)
        document.querySelectorAll('.category-chip').forEach(chip => {
            chip.classList.remove('active');
        });
        clickedChip.classList.add('active');
        filterAndSearch();
    }

    function filterAndSearch() {
        // (Function unchanged)
        const searchTerm = searchBar.value.toLowerCase();
        const activeChip = document.querySelector('.category-chip.active');
        const category = activeChip ? activeChip.dataset.category : '';
        const filteredItems = inventory.filter(item => {
            const matchesSearch = item.name.toLowerCase().includes(searchTerm);
            const matchesCategory = category ? item.category === category : true; 
            return matchesSearch && matchesCategory;
        });
        renderItems(filteredItems);
    }

    // --- Cart Functions ---
    // (addToCart, updateCartUI, removeFromCart are all unchanged)
    function addToCart(itemId) {
        const itemInStock = inventory.find(item => item.id === itemId);
        if (!itemInStock || itemInStock.quantity === 0) { alert('Item is out of stock.'); return; }
        const itemInCart = cart.find(item => item.id === itemId);
        if (itemInCart) {
            if (itemInCart.quantity >= itemInStock.quantity) { alert('No more stock available for this item.'); return; }
            itemInCart.quantity++;
        } else {
            cart.push({ id: itemInStock.id, name: itemInStock.name, price: itemInStock.price, quantity: 1 });
        }
        updateCartUI();
    }
    function updateCartUI() {
        if (cart.length === 0) {
            cartItemsList.innerHTML = '<p>Your cart is empty.</p>';
            cartTotalEl.innerHTML = 'Total: <span>₹0.00</span>'; 
            return;
        }
        cartItemsList.innerHTML = '';
        let total = 0;
        cart.forEach(item => {
            const cartItem = document.createElement('div');
            cartItem.className = 'cart-item';
            cartItem.innerHTML = `
                <div class_name="cart-item-info">
                    <strong>${item.name}</strong>
                    <span>₹${item.price.toFixed(2)} x ${item.quantity}</span>
                </div>
                <div class="cart-item-actions">
                    <button class="remove-from-cart-btn" data-id="${item.id}">&times;</button>
                </div>`;
            cartItem.querySelector('.remove-from-cart-btn').addEventListener('click', () => {
                removeFromCart(item.id);
            });
            cartItemsList.appendChild(cartItem);
            total += item.price * item.quantity;
        });
        cartTotalEl.innerHTML = `Total: <span>₹${total.toFixed(2)}</span>`;
    }
    function removeFromCart(itemId) {
        const itemInCart = cart.find(item => item.id === itemId);
        if (!itemInCart) return;
        itemInCart.quantity--;
        if (itemInCart.quantity === 0) {
            cart = cart.filter(item => item.id !== itemId);
        }
        updateCartUI();
    }
    // ---
    // UPDATED: handleCheckout
    // Now sends the username!
    // ---
    async function handleCheckout() {
        if (cart.length === 0) {
            alert('Your cart is empty.');
            return;
        }

        // Get username from our 'currentUser' variable
        const username = currentUser ? currentUser.username : 'Guest';

        try {
            const response = await fetch('/api/checkout', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                // Send a new object with username and cart
                body: JSON.stringify({ cart: cart, username: username }) 
            });

            const result = await response.json();
            if (result.success) {
                alert('Checkout successful! Your order has been placed.');
                localStorage.setItem('lastOrder', JSON.stringify(result.order));
                cart = [];
                updateCartUI();
                fetchInventory();
                window.open('/invoice', '_blank');
            } else {
                alert(`Checkout failed: ${result.message}`);
            }
        } catch (error) {
            console.error('Error during checkout:', error);
            alert('An error occurred during checkout. Please try again.');
        }
    }

    // ---
    // NEW: Logout Event Listener
    // ---
    logoutLink.addEventListener('click', (e) => {
        e.preventDefault();
        sessionStorage.removeItem('groceryUser');
        currentUser = null;
        checkLoginState(); // Update UI
        alert('You have been logged out.');
    });

    // --- Event Listeners ---
    searchBar.addEventListener('input', filterAndSearch);
    checkoutBtn.addEventListener('click', handleCheckout);

    // --- Initial Load ---
    checkLoginState(); // Check login on page load
    fetchInventory();
});