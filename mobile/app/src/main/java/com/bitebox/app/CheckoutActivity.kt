package com.bitebox.app

import android.os.Bundle
import android.widget.*
import androidx.appcompat.app.AppCompatActivity
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale
import kotlin.concurrent.thread

class CheckoutActivity : AppCompatActivity() {

    private val baseUrl = "http://10.0.2.2:8000"

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_checkout)

        val tvCheckoutSummary = findViewById<TextView>(R.id.tvCheckoutSummary)
        val tvCheckoutTotal = findViewById<TextView>(R.id.tvCheckoutTotal)
        val etCustomerName = findViewById<EditText>(R.id.etCustomerName)
        val etPickupTime = findViewById<EditText>(R.id.etPickupTime)
        val rgPaymentMethod = findViewById<RadioGroup>(R.id.rgPaymentMethod)
        val btnConfirmOrder = findViewById<Button>(R.id.btnConfirmOrder)
        val tvReceipt = findViewById<TextView>(R.id.tvReceipt)
        val btnBackToMenu = findViewById<Button>(R.id.btnBackToMenu)

        val cartJsonStr = intent.getStringExtra("CART_JSON") ?: "[]"
        val cartSummary = intent.getStringExtra("CART_SUMMARY") ?: ""
        val cartTotal = intent.getDoubleExtra("CART_TOTAL", 0.0)

        tvCheckoutSummary.text = cartSummary
        tvCheckoutTotal.text = "Total to Pay: RM ${String.format(Locale.US, "%.2f", cartTotal)}"

        btnBackToMenu.setOnClickListener { finish() }

        btnConfirmOrder.setOnClickListener {
            val customerName = etCustomerName.text.toString().trim().ifEmpty { "Walk-in Customer" }
            val pickupTime = etPickupTime.text.toString().trim().ifEmpty { "10:15" }
            val selectedPaymentId = rgPaymentMethod.checkedRadioButtonId
            val paymentMethod = findViewById<RadioButton>(selectedPaymentId)?.text?.toString() ?: "Cash at Counter"

            btnConfirmOrder.isEnabled = false
            tvReceipt.text = "Processing order with BiteBox server..."

            thread {
                try {
                    val conn = URL("$baseUrl/orders").openConnection() as HttpURLConnection
                    conn.requestMethod = "POST"
                    conn.setRequestProperty("Content-Type", "application/json")
                    conn.doOutput = true

                    val payload = JSONObject().apply {
                        put("customer_name", "$customerName ($paymentMethod)")
                        put("pickup_time", pickupTime)
                        put("items", JSONArray(cartJsonStr))
                    }

                    conn.outputStream.use { it.write(payload.toString().toByteArray()) }
                    val code = conn.responseCode
                    val stream = if (code in 200..299) conn.inputStream else conn.errorStream
                    val responseBody = stream.bufferedReader().readText()

                    runOnUiThread {
                        if (code == 201) {
                            val orderJson = JSONObject(responseBody)
                            val orderId = orderJson.optInt("id", 0)
                            tvReceipt.text = """
                                ✅ ORDER CONFIRMED (HTTP 201)
                                Order ID: #$orderId
                                Customer: $customerName
                                Pickup Time: $pickupTime
                                Payment: $paymentMethod
                                Total Paid: RM ${String.format(Locale.US, "%.2f", cartTotal)}
                                Status: Sent to Kitchen & Saved in PostgreSQL!
                            """.trimIndent()
                        } else {
                            btnConfirmOrder.isEnabled = true
                            tvReceipt.text = "Order Failed (HTTP $code):\n$responseBody"
                        }
                    }
                } catch (e: Exception) {
                    runOnUiThread {
                        btnConfirmOrder.isEnabled = true
                        tvReceipt.text = "Network Error: ${e.message}"
                    }
                }
            }
        }
    }
}