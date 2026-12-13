package com.bitebox.app

import android.content.Intent
import android.os.Bundle
import android.view.View
import android.widget.*
import androidx.appcompat.app.AppCompatActivity
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale
import kotlin.concurrent.thread

data class MenuItemData(
    val id: Int,
    val name: String,
    val description: String,
    val price: Double,
    val stock: Int
)

data class CartEntry(val item: MenuItemData, var quantity: Int)

class MainActivity : AppCompatActivity() {

    private val baseUrl = "http://10.0.2.2:8000"
    private val menuList = mutableListOf<MenuItemData>()
    private val cartList = mutableListOf<CartEntry>()

    private lateinit var spinnerMenu: Spinner
    private lateinit var tvSelectedItemCard: TextView
    private lateinit var etQuantity: EditText
    private lateinit var tvCartSummary: TextView
    private lateinit var tvTotal: TextView
    private lateinit var tvMenuStatus: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        val btnRefreshMenu = findViewById<Button>(R.id.btnRefreshMenu)
        spinnerMenu = findViewById(R.id.spinnerMenu)
        tvSelectedItemCard = findViewById(R.id.tvSelectedItemCard)
        etQuantity = findViewById(R.id.etQuantity)
        val btnAddToCart = findViewById<Button>(R.id.btnAddToCart)
        val btnClearCart = findViewById<Button>(R.id.btnClearCart)
        tvCartSummary = findViewById(R.id.tvCartSummary)
        tvTotal = findViewById(R.id.tvTotal)
        val btnProceedCheckout = findViewById<Button>(R.id.btnProceedCheckout)
        tvMenuStatus = findViewById(R.id.tvMenuStatus)

        spinnerMenu.onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
            override fun onItemSelected(parent: AdapterView<*>?, view: View?, pos: Int, id: Long) {
                if (pos in menuList.indices) {
                    val item = menuList[pos]
                    val icon = getItemIcon(item.name)
                    tvSelectedItemCard.text = """
                        $icon ${item.name}
                        ${item.description}
                        Price: RM ${String.format(Locale.US, "%.2f", item.price)}  |  Available Stock: ${item.stock}
                    """.trimIndent()
                }
            }
            override fun onNothingSelected(parent: AdapterView<*>?) {}
        }

        btnRefreshMenu.setOnClickListener { loadMenuFromServer() }

        btnAddToCart.setOnClickListener {
            val pos = spinnerMenu.selectedItemPosition
            if (pos < 0 || menuList.isEmpty()) {
                tvMenuStatus.text = "Please load the menu first."
                return@setOnClickListener
            }

            val qty = etQuantity.text.toString().toIntOrNull() ?: 0
            if (qty <= 0) {
                tvMenuStatus.text = "Enter a valid quantity (1 or more)."
                return@setOnClickListener
            }

            val selected = menuList[pos]
            val existing = cartList.find { it.item.id == selected.id }
            if (existing != null) {
                existing.quantity += qty
            } else {
                cartList.add(CartEntry(selected, qty))
            }

            updateCartDisplay()
            tvMenuStatus.text = "Added ${qty}x ${selected.name} to cart."
        }

        btnClearCart.setOnClickListener {
            cartList.clear()
            updateCartDisplay()
            tvMenuStatus.text = "Cart cleared."
        }

        btnProceedCheckout.setOnClickListener {
            if (cartList.isEmpty()) {
                tvMenuStatus.text = "Your cart is empty! Add at least one item."
                return@setOnClickListener
            }

            val itemsJson = JSONArray()
            val summaryLines = StringBuilder()
            var total = 0.0

            for (entry in cartList) {
                val subtotal = entry.item.price * entry.quantity
                total += subtotal
                summaryLines.append("${getItemIcon(entry.item.name)} ${entry.quantity}x ${entry.item.name} — RM ${String.format(Locale.US, "%.2f", subtotal)}\n")

                itemsJson.put(JSONObject().apply {
                    put("menu_item_id", entry.item.id)
                    put("quantity", entry.quantity)
                })
            }

            val intent = Intent(this, CheckoutActivity::class.java).apply {
                putExtra("CART_JSON", itemsJson.toString())
                putExtra("CART_SUMMARY", summaryLines.toString().trim())
                putExtra("CART_TOTAL", total)
            }
            startActivity(intent)
        }

        loadMenuFromServer()
    }

    private fun getItemIcon(name: String): String {
        val lower = name.lowercase(Locale.US)
        return when {
            "latte" in lower || "coffee" in lower || "americano" in lower || "mocha" in lower -> "☕"
            "matcha" in lower || "tea" in lower -> "🍵"
            "cake" in lower || "croissant" in lower || "pastry" in lower || "muffin" in lower -> "🥐"
            "sandwich" in lower || "toast" in lower || "nasi" in lower -> "🥪"
            else -> "🍽️"
        }
    }

    private fun updateCartDisplay() {
        if (cartList.isEmpty()) {
            tvCartSummary.text = "Cart is empty."
            tvTotal.text = "Total: RM 0.00"
            return
        }

        val sb = StringBuilder()
        var total = 0.0
        for (entry in cartList) {
            val subtotal = entry.item.price * entry.quantity
            total += subtotal
            sb.append("${getItemIcon(entry.item.name)} ${entry.quantity}x ${entry.item.name} — RM ${String.format(Locale.US, "%.2f", subtotal)}\n")
        }
        tvCartSummary.text = sb.toString().trim()
        tvTotal.text = "Total: RM ${String.format(Locale.US, "%.2f", total)}"
    }

    private fun loadMenuFromServer() {
        tvMenuStatus.text = "Connecting to BiteBox API..."
        thread {
            try {
                val conn = URL("$baseUrl/menu").openConnection() as HttpURLConnection
                conn.requestMethod = "GET"
                val response = conn.inputStream.bufferedReader().readText()
                val array = JSONArray(response)

                menuList.clear()
                val labels = mutableListOf<String>()
                for (i in 0 until array.length()) {
                    val obj = array.getJSONObject(i)
                    val item = MenuItemData(
                        id = obj.getInt("id"),
                        name = obj.getString("name"),
                        description = obj.optString("description", "Freshly prepared cafe item"),
                        price = obj.getDouble("price"),
                        stock = obj.getInt("stock_qty")
                    )
                    menuList.add(item)
                    labels.add("${getItemIcon(item.name)} ${item.name} — RM ${String.format(Locale.US, "%.2f", item.price)} (${item.stock} left)")
                }

                runOnUiThread {
                    spinnerMenu.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item, labels)
                    tvMenuStatus.text = "Live menu synced (${menuList.size} items)."
                }
            } catch (e: Exception) {
                runOnUiThread {
                    tvMenuStatus.text = "Error: ${e.message}. Make sure Docker is running!"
                }
            }
        }
    }
}