#ifndef EXPR_TYPE_CHECK_HPP
#define EXPR_TYPE_CHECK_HPP

#include "expr.hpp"

class TypeCheckVisitor : public ExprNodeVisitor
{
    static bool isArithmetic(ExprType t) { return t == ExprType::Integer || t == ExprType::Float; }

    template<typename... Types>
    static bool hasError(Types... types)
    {
        return ((types == ExprType::ErrorType) || ...);
    }

    static ExprType promoteArithmetic(ExprType lhs, ExprType rhs)
    {
        if (lhs == ExprType::Integer && rhs == ExprType::Integer) {
            return ExprType::Integer;
        }
        return ExprType::Float;
    }

    ExprType evalType(const Expr& expr)
    {
        expr.accept(*this);
        return expr.getType();
    }

    template<typename Rule>
    void checkUnary(UnaryOperator& op, Rule rule)
    {
        ExprType operand = evalType(op.getOperand());
        if (hasError(operand)) {
            op.setType(ExprType::ErrorType);
            return;
        }
        op.setType(rule(operand));
    }

    template<typename Rule>
    void checkBinary(BinaryOperator& op, Rule rule)
    {
        ExprType lhs = evalType(op.getLHS());
        ExprType rhs = evalType(op.getRHS());
        if (hasError(lhs, rhs)) {
            op.setType(ExprType::ErrorType);
            return;
        }
        op.setType(rule(lhs, rhs));
    }

  public:
    void visit(Variable&) override {}
    void visit(IntegerConstant&) override {}
    void visit(FloatConstant&) override {}
    void visit(BooleanConstant&) override {}

    void visit(UnaryArithOp& u) override
    {
        checkUnary(u, [](ExprType e) {
            if (isArithmetic(e)) {
                return e;
            }
            return ExprType::ErrorType;
        });
    }

    void visit(LogicalNotOp& l) override
    {
        checkUnary(l, [](ExprType e) {
            if (e == ExprType::Boolean) {
                return ExprType::Boolean;
            }
            return ExprType::ErrorType;
        });
    }

    void visit(BinaryArithOp& b) override
    {
        checkBinary(b, [](ExprType e, ExprType f) {
            if (isArithmetic(e) && isArithmetic(f)) {
                return promoteArithmetic(e, f);
            }
            return ExprType::ErrorType;
        });
    }

    void visit(EqualityOp& eq) override
    {
        checkBinary(eq, [](ExprType e, ExprType f) {
            if (e == f) {
                return ExprType::Boolean;
            } else if (isArithmetic(e) && isArithmetic(f)) {
                return ExprType::Boolean;
            }
            return ExprType::ErrorType;
        });
    }

    void visit(RelationalOp& r) override
    {
        checkBinary(r, [](ExprType e, ExprType f) {
            if (isArithmetic(e) && isArithmetic(f)) {
                return ExprType::Boolean;
            }
            return ExprType::ErrorType;
        });
    }

    void visit(BinaryLogicalOp& b) override
    {
        checkBinary(b, [](ExprType e, ExprType f) {
            if (e == ExprType::Boolean && f == ExprType::Boolean) {
                return ExprType::Boolean;
            }
            return ExprType::ErrorType;
        });
    }

    void visit(ConditionalOp& c) override
    {
        ExprType cond = evalType(c.getCondition());
        ExprType etrue = evalType(c.getExprTrue());
        ExprType efalse = evalType(c.getExprFalse());
        if (hasError(cond, etrue, efalse)) {
            c.setType(ExprType::ErrorType);
        } else if (cond != ExprType::Boolean) {
            c.setType(ExprType::ErrorType);
        } else if (isArithmetic(etrue) && isArithmetic(efalse)) {
            c.setType(promoteArithmetic(etrue, efalse));
        } else if (etrue == efalse) {
            c.setType(etrue);
        } else {
            c.setType(ExprType::ErrorType);
        }
    }
};

/// @brief Performs type checking on the expression @c expr, including all of
/// its subexpressions.
/// @param expr The expression, which is the root of the AST.
inline void
typeCheck(Expr& expr)
{
    TypeCheckVisitor visitor;
    expr.accept(visitor);
}

#endif // EXPR_TYPE_CHECK_HPP
