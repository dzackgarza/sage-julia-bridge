from __future__ import annotations

import unittest

from sage.all import QQ, ZZ, matrix

from sage_julia_bridge import (
    Julia,
    JuliaError,
    JuliaHandle,
)


class OscarCoercionTest(unittest.TestCase):
    """Structured sage() coercion of Oscar/Nemo values (issue #1, milestone M1).

    Covers the canonical exact conversions: Nemo.ZZRingElem, Nemo.QQFieldElem,
    Nemo.ZZMatrix, Nemo.QQMatrix, and vectors of the scalar types. ZZ/QQ admit
    a unique parent identification, so a parentless wire encoding is exact.
    """

    bridge: Julia

    @classmethod
    def setUpClass(cls) -> None:
        cls.bridge = Julia()
        cls.bridge.eval("using Oscar")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.bridge.quit()

    def test_zz_scalar(self) -> None:
        result = self.bridge.sage("det(matrix(ZZ,[2 1;1 2]))")
        self.assertEqual(result, ZZ(3))
        self.assertIs(result.parent(), ZZ)

    def test_zz_scalar_exceeds_machine_precision(self) -> None:
        result = self.bridge.sage("factorial(ZZ(30))")
        self.assertEqual(result, ZZ(30).factorial())
        self.assertIs(result.parent(), ZZ)

    def test_qq_scalar(self) -> None:
        result = self.bridge.sage("QQ(1,3)")
        self.assertEqual(result, QQ(1) / QQ(3))
        self.assertIs(result.parent(), QQ)

    def test_zz_matrix(self) -> None:
        result = self.bridge.sage("matrix(ZZ,[1 2;3 4])")
        self.assertEqual(result, matrix(ZZ, [[1, 2], [3, 4]]))
        self.assertIs(result.base_ring(), ZZ)

    def test_qq_matrix(self) -> None:
        result = self.bridge.sage("matrix(QQ,[1 2;3 4])")
        self.assertEqual(result, matrix(QQ, [[1, 2], [3, 4]]))
        self.assertIs(result.base_ring(), QQ)

    def test_qq_matrix_nonintegral_entries(self) -> None:
        result = self.bridge.sage("matrix(QQ,[1//2 2;3 4//3])")
        expected = matrix(QQ, [[QQ(1) / QQ(2), 2], [3, QQ(4) / QQ(3)]])
        self.assertEqual(result, expected)
        self.assertIs(result.base_ring(), QQ)

    def test_vector_of_zz_elements(self) -> None:
        result = self.bridge.sage("[ZZ(1), ZZ(2), ZZ(3)]")
        self.assertEqual(result, [ZZ(1), ZZ(2), ZZ(3)])

    def test_vector_of_qq_elements(self) -> None:
        result = self.bridge.sage("[QQ(1,2), QQ(3,4)]")
        self.assertEqual(result, [QQ(1) / QQ(2), QQ(3) / QQ(4)])

    def test_handle_roundtrip_through_oscar(self) -> None:
        module = self.bridge.sage("free_module(QQ, 2)")
        self.assertIsInstance(module, JuliaHandle)
        self.assertEqual(self.bridge.call("rank", module), ZZ(2))

    def test_ring_as_call_argument(self) -> None:
        m = matrix(ZZ, [[1, 2], [3, 4]])
        result = self.bridge.call("matrix", ZZ, m)
        self.assertEqual(result, m)
        self.assertIs(result.base_ring(), ZZ)

    def test_toplevel_parent_shares_identity_with_elements(self) -> None:
        from sage.all import PolynomialRing

        R = PolynomialRing(QQ, "s")
        self.bridge.set("Rring", R)
        self.bridge.set("pelem", R.gen() + 1)
        self.assertEqual(self.bridge.eval("parent(pelem) === Rring"), "true")

    def test_localization_map_requires_exact_oscar_source_parent(self) -> None:
        from sage.all import PolynomialRing

        R = PolynomialRing(QQ, ["x", "y"], order="degrevlex")
        x, y = R.gens()

        self.bridge.eval(
            """
Rnative, (xnative, ynative) = polynomial_ring(QQ, [:x, :y])
Pnative = ideal(Rnative, [xnative])
Unative = complement_of_prime_ideal(Pnative, check=false)
RLnative, iotanative = localization(Rnative, Unative)
"""
        )
        self.bridge.set("native_probe_poly", x + y)
        self.assertFalse(self.bridge.sage("parent(native_probe_poly) === Rnative"))
        with self.assertRaises(JuliaError):
            self.bridge.sage("iotanative(native_probe_poly)")

        self.bridge.set("RfromSageProbe", R)
        self.bridge.eval(
            """
xsageProbe, ysageProbe = gens(RfromSageProbe)
PfromSageProbe = ideal(RfromSageProbe, [xsageProbe])
UfromSageProbe = complement_of_prime_ideal(PfromSageProbe, check=false)
RLfromSageProbe, iotafromSageProbe = localization(RfromSageProbe, UfromSageProbe)
"""
        )
        self.bridge.set("sage_parent_probe_poly", x + y)
        self.assertTrue(self.bridge.sage("parent(sage_parent_probe_poly) === RfromSageProbe"))
        self.assertTrue(
            self.bridge.sage(
                """
begin
    value = iotafromSageProbe(sage_parent_probe_poly)
    parent(value) === RLfromSageProbe && value == iotafromSageProbe(xsageProbe + ysageProbe)
end
"""
            )
        )

    def test_retained_polynomials_preserve_distinct_oscar_parents(self) -> None:
        from sage.all import PolynomialRing

        native_ring = PolynomialRing(QQ, ["x", "y"], order="degrevlex")
        self.bridge.set("identity_native_R", native_ring)
        self.bridge.eval("""
identity_R1, (identity_x1, identity_y1) = polynomial_ring(QQ, [:x, :y]; cached=false)
identity_R2, (identity_x2, identity_y2) = polynomial_ring(QQ, [:x, :y]; cached=false)
identity_f1 = identity_x1 + identity_y1
identity_f2 = identity_x2 + identity_y2
identity_parent_matches(R, f) = parent(f) === R
""")
        native_backend_ring = self.bridge.resolve("identity_native_R")
        native_result = self.bridge.call("+", *native_ring.gens())
        self.assertIs(native_result.parent(), native_ring)
        self.assertEqual(native_result, sum(native_ring.gens()))
        self.assertTrue(self.bridge.call("identity_parent_matches", native_backend_ring, native_result))
        first_ring = self.bridge.resolve("identity_R1")
        second_ring = self.bridge.resolve("identity_R2")
        self.assertFalse(first_ring.backend_identical(second_ring))
        self.assertFalse(native_backend_ring.backend_identical(first_ring))
        self.assertFalse(native_backend_ring.backend_identical(second_ring))
        for index, ring, other_ring in ((1, first_ring, second_ring), (2, second_ring, first_ring)):
            with self.subTest(index=index):
                generator = self.bridge.resolve(f"identity_x{index}")
                polynomial = self.bridge.resolve(f"identity_f{index}")
                called_generator = self.bridge.call("gen", ring, 1)
                called_polynomial = self.bridge.call("+", generator, polynomial)
                batch_polynomial = self.bridge.batch(
                    [{"op": "call", "function": "+", "args": [generator, polynomial]}]
                )
                nested_generator = self.bridge.call("gens", ring)[0]
                for element in (generator, polynomial, called_generator, called_polynomial, batch_polynomial, nested_generator):
                    self.assertTrue(self.bridge.call("identity_parent_matches", ring, element))
                    self.assertFalse(self.bridge.call("identity_parent_matches", other_ring, element))
                    self.assertFalse(self.bridge.call("identity_parent_matches", native_backend_ring, element))
                prime = self.bridge.call("ideal", ring, [called_generator])
                units = self.bridge.call("complement_of_prime_ideal", prime, check=False)
                local_ring, inclusion = self.bridge.call("localization", ring, units)
                localized = inclusion(called_polynomial)
                self.assertTrue(self.bridge.call("identity_parent_matches", local_ring, localized))
                self.assertTrue(self.bridge.call("is_unit", localized))
                self.assertFalse(self.bridge.call("is_unit", inclusion(generator)))
                computed = self.bridge.batch(
                    [{"op": "call", "function": "+", "args": [generator, polynomial]}],
                    result="retained",
                )
                self.assertTrue(self.bridge.call("identity_parent_matches", ring, computed))
                self.assertFalse(self.bridge.call("identity_parent_matches", other_ring, computed))
                native_generator = generator.sage()
                native_polynomial = polynomial.sage()
                self.assertEqual(computed.sage(), native_generator + native_polynomial)
                self.assertEqual(called_polynomial.sage(), native_generator + native_polynomial)
                self.assertTrue(self.bridge.call("identity_parent_matches", ring, generator))

    def test_parent_objects_decode(self) -> None:
        from sage.all import GF

        integer_ring = self.bridge.sage("ZZ")
        finite_field = self.bridge.sage("GF(7)")

        self.assertIsInstance(integer_ring, JuliaHandle)
        self.assertIsInstance(finite_field, JuliaHandle)
        self.assertIs(integer_ring.sage(), ZZ)
        self.assertIs(finite_field.sage(), GF(7))

    def test_qualified_import_oscar(self) -> None:
        with Julia() as bridge:
            bridge.eval("import Oscar")
            result = bridge.sage("Oscar.det(Oscar.matrix(Oscar.ZZ,[2 1;1 2]))")
            self.assertEqual(result, ZZ(3))
            self.assertIs(result.parent(), ZZ)


if __name__ == "__main__":
    unittest.main()
