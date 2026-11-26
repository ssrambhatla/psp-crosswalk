import java.util.Locale;

/**
 * Dependency-free test for PixRefundMapper.
 * Exits non-zero on failure.
 */
public class PixRefundTest {
    public static void main(String[] args) {
        try {
            testRequestMapping();
            testStatusMapping();
            testErrorMapping();
            System.out.println("PixRefund tests passed successfully.");
        } catch (Throwable t) {
            System.err.println("Test failed: " + t.getMessage());
            t.printStackTrace();
            System.exit(1);
        }
    }

    private static void testRequestMapping() {
        String mtcn = "ABC1234567890XYZ";
        String refId = "E12345678901234567890123456789012";
        String amount = "7.50";

        // Test seq 0
        PixRefundRequest req0 = PixRefundMapper.mapRequest(refId, mtcn, 0, amount);
        assertEquality(refId, req0.getE2eid(), "e2eid mismatch");
        assertEquality(mtcn, req0.getId(), "id mismatch for seq 0");
        assertEquality(amount, req0.getValor(), "valor mismatch");

        // Test seq 1 with Arabic locale to ensure ASCII digits via Locale.ROOT
        Locale originalLocale = Locale.getDefault();
        try {
            Locale.setDefault(new Locale("ar", "EG"));
            PixRefundRequest req1 = PixRefundMapper.mapRequest(refId, mtcn, 1, amount);
            assertEquality(mtcn + "01", req1.getId(), "id mismatch for seq 1 in ar-EG locale");
        } finally {
            Locale.setDefault(originalLocale);
        }
    }

    private static void testStatusMapping() {
        assertEquality(PixRefundStatus.NEW, PixRefundMapper.mapStatus("EM_PROCESSAMENTO"), "NEW mapping fail");
        assertEquality(PixRefundStatus.REFUNDED, PixRefundMapper.mapStatus("DEVOLVIDO"), "REFUNDED mapping fail");
        assertEquality(PixRefundStatus.REFUND_FAILED, PixRefundMapper.mapStatus("NAO_REALIZADO"), "FAILED mapping fail");
        assertEquality(PixRefundStatus.UNMAPPED, PixRefundMapper.mapStatus("SOMETHING_ELSE"), "UNMAPPED mapping fail");
    }

    private static void testErrorMapping() {
        assertEquality(PixRefundError.NOT_FOUND, PixRefundMapper.mapError("PixDevolucaoNaoEncontrada"), "NOT_FOUND mapping fail");
        assertEquality(PixRefundError.UNKNOWN, PixRefundMapper.mapError("PixDevolucaoInvalida"), "Invalida mapping fail");
        assertEquality(PixRefundError.UNKNOWN, PixRefundMapper.mapError("NaoEncontrado"), "NaoEncontrado mapping fail");
        assertEquality(PixRefundError.UNKNOWN, PixRefundMapper.mapError("RandomError"), "Generic error mapping fail");
    }

    private static void assertEquality(Object expected, Object actual, String message) {
        if (expected == null && actual == null) return;
        if (expected != null && expected.equals(actual)) return;
        throw new RuntimeException(message + ": expected <" + expected + "> but was <" + actual + ">");
    }
}