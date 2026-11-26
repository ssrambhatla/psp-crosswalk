/**
 * POJO for the Pix refund request body and parameters.
 * Transcribed from approved mapping table.
 */
public class PixRefundRequest {
    private final String e2eid;
    private final String id;
    private final String valor;

    public PixRefundRequest(String e2eid, String id, String valor) {
        this.e2eid = e2eid;
        this.id = id;
        this.valor = valor;
    }

    public String getE2eid() {
        return e2eid;
    }

    public String getId() {
        return id;
    }

    public String getValor() {
        return valor;
    }
}