import java.util.Locale;

/**
 * Mapper for Pix Refund request fields, status, and errors.
 * Transcribed from approved mapping table.
 */
public class PixRefundMapper {

    /**
     * Maps request fields.
     * e2eid = processorRefId (never MTCN).
     * id = MTCN (seq 0) or MTCN + 2-digit seq (seq > 0).
     * valor = amount string unchanged.
     */
    public static PixRefundRequest mapRequest(String processorRefId, String mtcn, int seq, String amount) {
        String id;
        if (seq == 0) {
            id = mtcn;
        } else {
            // Formatted with Locale.ROOT to ensure ASCII digits
            id = mtcn + String.format(Locale.ROOT, "%02d", seq);
        }
        return new PixRefundRequest(processorRefId, id, amount);
    }

    /**
     * Maps PSP status to WU status.
     * Unknown statuses map to UNMAPPED.
     */
    public static PixRefundStatus mapStatus(String pspStatus) {
        if ("EM_PROCESSAMENTO".equals(pspStatus)) {
            return PixRefundStatus.NEW;
        } else if ("DEVOLVIDO".equals(pspStatus)) {
            return PixRefundStatus.REFUNDED;
        } else if ("NAO_REALIZADO".equals(pspStatus)) {
            return PixRefundStatus.REFUND_FAILED;
        }
        return PixRefundStatus.UNMAPPED;
    }

    /**
     * Maps PSP error types to WU reason codes.
     * Unknown or explicitly unmapped errors map to UNKNOWN.
     */
    public static PixRefundError mapError(String pspErrorType) {
        if ("PixDevolucaoNaoEncontrada".equals(pspErrorType)) {
            return PixRefundError.NOT_FOUND;
        }
        // Covers PixDevolucaoInvalida, NaoEncontrado, AcessoNegado, ServicoIndisponivel, and others
        return PixRefundError.UNKNOWN;
    }
}